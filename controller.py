import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from os_ken.base import app_manager
from os_ken.controller import ofp_event
from os_ken.controller.handler import (
    CONFIG_DISPATCHER,
    DEAD_DISPATCHER,
    MAIN_DISPATCHER,
    set_ev_cls,
)
from os_ken.lib import hub
from os_ken.lib.packet import ether_types, ethernet, packet
from os_ken.ofproto import ofproto_v1_3

CONTROLLER_INSTANCE = None


class RestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/stats" and CONTROLLER_INSTANCE is not None:
            data = json.dumps(CONTROLLER_INSTANCE.port_rates).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode() or "{}")
        if self.path == "/quarantine" and CONTROLLER_INSTANCE is not None:
            CONTROLLER_INSTANCE.set_quarantine(body["ip"], body["block"])
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Keep terminal clean


class GraduatedSDNController(app_manager.OSKenApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        global CONTROLLER_INSTANCE
        CONTROLLER_INSTANCE = self
        self.mac_to_port = {}
        self.datapaths = {}
        self.prev_stats = {}
        self.port_rates = {}
        self.monitor_thread = hub.spawn(self._monitor)

        server = ThreadingHTTPServer(("127.0.0.1", 8080), RestHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.logger.info("os-ken controller & REST API ready on port 8080")

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, DEAD_DISPATCHER])
    def _state_change_handler(self, ev):
        dp = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[dp.id] = dp
        elif ev.state == DEAD_DISPATCHER and dp.id in self.datapaths:
            del self.datapaths[dp.id]

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        dp = ev.msg.datapath
        parser = dp.ofproto_parser
        ofp = dp.ofproto
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofp.OFPP_CONTROLLER, ofp.OFPCML_NO_BUFFER)]
        self._add_flow(dp, 0, match, actions)

    def _add_flow(self, dp, priority, match, actions, idle_timeout=0):
        ofp = dp.ofproto
        parser = dp.ofproto_parser
        inst = [parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(
            datapath=dp,
            priority=priority,
            match=match,
            instructions=inst,
            idle_timeout=idle_timeout,
        )
        dp.send_msg(mod)

    def set_quarantine(self, src_ip, block=True):
        for dp in self.datapaths.values():
            parser = dp.ofproto_parser
            ofp = dp.ofproto
            match = parser.OFPMatch(eth_type=0x0800, ipv4_src=src_ip)
            if block:
                # Priority 100 drop rule with auto-release after 10s
                self._add_flow(dp, 100, match, [], idle_timeout=10)
            else:
                mod = parser.OFPFlowMod(
                    datapath=dp,
                    command=ofp.OFPFC_DELETE,
                    out_port=ofp.OFPP_ANY,
                    out_group=ofp.OFPG_ANY,
                    match=match,
                )
                dp.send_msg(mod)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        dp = msg.datapath
        ofp = dp.ofproto
        parser = dp.ofproto_parser
        in_port = msg.match["in_port"]

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        dpid = dp.id
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][eth.src] = in_port

        out_port = self.mac_to_port[dpid].get(eth.dst, ofp.OFPP_FLOOD)
        actions = [parser.OFPActionOutput(out_port)]
        if out_port != ofp.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=eth.dst, eth_src=eth.src)
            self._add_flow(dp, 10, match, actions, idle_timeout=30)

        out = parser.OFPPacketOut(
            datapath=dp,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=actions,
            data=msg.data if msg.buffer_id == ofp.OFP_NO_BUFFER else None,
        )
        dp.send_msg(out)

    def _monitor(self):
        while True:
            for dp in list(self.datapaths.values()):
                parser = dp.ofproto_parser
                req = parser.OFPPortStatsRequest(dp, 0, dp.ofproto.OFPP_ANY)
                dp.send_msg(req)
            hub.sleep(1.0)

    @set_ev_cls(ofp_event.EventOFPPortStatsReply, MAIN_DISPATCHER)
    def _port_stats_reply_handler(self, ev):
        now = time.time()
        dpid = ev.msg.datapath.id
        for stat in ev.msg.body:
            if stat.port_no > 100:  # Ignore internal LOCAL port
                continue
            key = f"{dpid}-{stat.port_no}"
            prev = self.prev_stats.get(key)
            if prev:
                dt = max(now - prev["t"], 0.1)
                self.port_rates[str(stat.port_no)] = {
                    "rx_pps": round((stat.rx_packets - prev["rx_p"]) / dt, 2),
                    "rx_bps": round((stat.rx_bytes - prev["rx_b"]) * 8 / dt, 2),
                    "tx_pps": round((stat.tx_packets - prev["tx_p"]) / dt, 2),
                }
            self.prev_stats[key] = {
                "t": now,
                "rx_p": stat.rx_packets,
                "rx_b": stat.rx_bytes,
                "tx_p": stat.tx_packets,
            }

if __name__ == "__main__":
    app_manager.AppManager.run_apps(["controller"])
