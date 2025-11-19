"""
TCP Connection Diagnostics
Test basic network connectivity to the RFID reader
"""

import sys
import socket
import ipaddress

def test_host_reachable(ip_address, port, timeout=3):
    """Test if host is reachable on specific port"""
    print(f"\n[Test 1] Testing TCP connection to {ip_address}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip_address, port))
        sock.close()
        
        if result == 0:
            print(f"  ✓ Port {port} is OPEN (reader is responding)")
            return True
        else:
            print(f"  ✗ Port {port} is CLOSED or filtered (no response)")
            return False
    except socket.gaierror:
        print(f"  ✗ Could not resolve hostname: {ip_address}")
        return False
    except socket.error as e:
        print(f"  ✗ Connection error: {e}")
        return False

def test_ping(ip_address):
    """Test if IP is reachable with ping"""
    print(f"\n[Test 2] Pinging {ip_address}...")
    import subprocess
    import platform
    
    try:
        # Use different ping command for Windows vs Unix
        param = '-n' if platform.system() == 'Windows' else '-c'
        cmd = ['ping', param, '1', ip_address]
        
        result = subprocess.run(cmd, capture_output=True, timeout=5)
        if result.returncode == 0:
            print(f"  ✓ Host {ip_address} is reachable")
            return True
        else:
            print(f"  ✗ Host {ip_address} is not reachable (check IP/network)")
            return False
    except Exception as e:
        print(f"  ✗ Ping failed: {e}")
        return False

def test_local_ip():
    """Show local IP address"""
    print(f"\n[Test 0] Local Network Information:")
    try:
        # Get local hostname
        hostname = socket.gethostname()
        print(f"  Hostname: {hostname}")
        
        # Get local IP
        local_ip = socket.gethostbyname(hostname)
        print(f"  Local IP: {local_ip}")
        
        # Check if IPs are on same subnet
        return local_ip
    except Exception as e:
        print(f"  Error: {e}")
        return None

def validate_ip(ip_str):
    """Validate IP address format"""
    try:
        ipaddress.IPv4Address(ip_str)
        return True
    except ipaddress.AddressValueError:
        return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python tools/tcp_diagnose.py <ip_address> [port]")
        print("Example: python tools/tcp_diagnose.py 192.168.1.100 8088")
        sys.exit(1)
    
    ip_address = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8088
    
    print("="*60)
    print("TCP Connection Diagnostic Tool")
    print("="*60)
    
    # Validate IP format
    if not validate_ip(ip_address):
        print(f"✗ Invalid IP address: {ip_address}")
        sys.exit(1)
    
    # Run diagnostics
    local_ip = test_local_ip()
    ping_ok = test_ping(ip_address)
    tcp_ok = test_host_reachable(ip_address, port)
    
    # Summary
    print(f"\n{'='*60}")
    print("Summary:")
    print(f"{'='*60}")
    
    if tcp_ok:
        print(f"✓ SUCCESS: Reader is reachable at {ip_address}:{port}")
        print("  → You can now use the TCP client to connect")
    else:
        print(f"✗ FAILED: Cannot reach reader at {ip_address}:{port}")
        print("\nTroubleshooting steps:")
        if not ping_ok:
            print("  1. Check if reader IP address is correct")
            print("  2. Verify reader is powered on and connected to network")
            print("  3. Check network connectivity (cable, WiFi)")
            print("  4. Check if PC and reader are on same subnet")
            print(f"     (Your IP: {local_ip})")
            print("     (Reader IP: " + ip_address + ")")
        else:
            print("  1. Host is reachable but TCP port may be blocked")
            print(f"  2. Verify TCP port {port} is correct for your reader")
            print("  3. Check reader configuration (may use different port)")
            print("  4. Check Windows Firewall settings")
            print("  5. Check if reader software is running")

if __name__ == '__main__':
    main()
