"""Exercise native Windows ownership against real IPv4/IPv6 sockets."""
import base64
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import unittest

REPO=Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.name=='nt','Windows TCP owner contract')
class TcpListenerOwnership(unittest.TestCase):
    def test_real_listener_is_found_but_connected_socket_is_not_a_listener(self):
        shell=os.environ.get('DSH_TEST_LAUNCHER_SHELL') or shutil.which('pwsh.exe')
        self.assertTrue(shell,'PowerShell is required for native launcher check')
        for family,host in ((socket.AF_INET,'127.0.0.1'),(socket.AF_INET6,'::1')):
            with self.subTest(family=host),socket.socket(family) as listener,socket.socket(family) as bound:
                listener.bind((host,0));listener.listen()
                bound.bind((host,0))  # BIND without LISTEN must not be accepted.
                with socket.create_connection((host,listener.getsockname()[1]),timeout=2) as client:
                    peer,_=listener.accept()
                    with peer:
                        listen_port=listener.getsockname()[1];connected_port=client.getsockname()[1]
                        source=str(REPO/'scripts/launcher-process.cs').replace("'","''")
                        code=f"""$ErrorActionPreference='Stop';Add-Type -Path '{source}';
@{{listener=@([DshLauncherProcess]::ListeningPids({listen_port}));connected=@([DshLauncherProcess]::ListeningPids({connected_port}));bound=@([DshLauncherProcess]::ListeningPids({bound.getsockname()[1]}))}}|ConvertTo-Json -Compress"""
                        encoded=base64.b64encode(code.encode('utf-16le')).decode()
                        result=subprocess.run([shell,'-NoProfile','-NonInteractive','-EncodedCommand',encoded],capture_output=True,encoding='utf-8',errors='replace',timeout=15)
                        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                        row=json.loads(result.stdout)
                        self.assertEqual(row['listener'],[os.getpid()],'bound/listening socket ownership was lost')
                        self.assertEqual(row['connected'],[],'established outbound socket was reported as listener')
                        self.assertEqual(row['bound'],[],'BIND without LISTEN was reported as listener')

if __name__=='__main__':unittest.main()
