"""Optional Python network denial for the offline acceptance run.

This is a test guard, not an OS security sandbox. Native DLL network calls are
outside the Python audit hook; the final clean-machine test remains a release gate.
"""
import ipaddress
import os
import sys

if os.environ.get('M1_OFFLINE_GUARD') == '1':
    def network_guard(event, args):
        if event in ('socket.connect', 'socket.getaddrinfo'):
            target = args[1][0] if event == 'socket.connect' else args[0]
            if target == 'localhost':
                return
            try:
                if ipaddress.ip_address(target).is_loopback:
                    return
            except ValueError:
                pass
            raise PermissionError(f'M1 offline guard denied network access: {target}')
    sys.addaudithook(network_guard)
