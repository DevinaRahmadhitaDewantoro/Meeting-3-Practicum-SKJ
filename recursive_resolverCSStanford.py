import dns.message
import dns.query
import dns.rdatatype
import random
import socket

# ==============================
# Simple Recursive Resolver
# ==============================

# A list of root server IPs (you can pick randomly from here)
ROOT_SERVERS = [
    "198.41.0.4",      # a.root-servers.net
    "199.9.14.201",    # b.root-servers.net
    "192.33.4.12",     # c.root-servers.net
    "199.7.91.13",     # d.root-servers.net
    "192.203.230.10",  # e.root-servers.net
    "192.5.5.241",     # f.root-servers.net
    "192.112.36.4",    # g.root-servers.net
    "198.97.190.53",   # h.root-servers.net
    "192.36.148.17",   # i.root-servers.net
    "192.58.128.30",   # j.root-servers.net
    "193.0.14.129",    # k.root-servers.net
    "199.7.83.42",     # l.root-servers.net
    "202.12.27.33"     # m.root-servers.net
]

def resolve(domain, qtype="A"):
    """
    Recursively resolve a domain name starting from root servers.
    
    domain: the domain to resolve (string)
    qtype: query type (default "A")
    """
    # Pick a random root server to start with
    current_server = random.choice(ROOT_SERVERS)
    hops = []  # keep track of hop sequence
    
    while True:
        # Save the hop for debugging/printing later
        hops.append(current_server)
        print(f"\n[+] Querying {current_server} for {domain} {qtype}")
        
        # Build a DNS query message
        query = dns.message.make_query(domain, qtype)
        
        try:
            # Send query to current server (UDP, port 53)
            response = dns.query.udp(query, current_server, timeout=3)
        except Exception as e:
            print(f"[!] Error querying {current_server}: {e}")
            return None, hops
        
        # 1. Check if we got an ANSWER section
        if response.answer:
            print("[+] Got an ANSWER section!")
            for rrset in response.answer:
                print(rrset)
                # Handle CNAME (follow until final A/AAAA)
                if rrset.rdtype == dns.rdatatype.CNAME:
                    cname_target = str(rrset[0].target)
                    print(f"[CNAME] Following CNAME to {cname_target}")
                    domain = cname_target
                    break
                elif rrset.rdtype in [dns.rdatatype.A, dns.rdatatype.AAAA]:
                    # Final answer found!
                    return rrset, hops
        
        # 2. If no direct ANSWER, check ADDITIONAL for IPs of next servers
        if response.additional:
            print("[*] Found IPs in ADDITIONAL section")
            for rrset in response.additional:
                if rrset.rdtype == dns.rdatatype.A:
                    # Use the first IP from additional
                    current_server = str(rrset[0])
                    break
            else:
                # If no A record found in ADDITIONAL, continue to AUTHORITY
                pass
            continue
        
        # 3. If ADDITIONAL has no usable IPs, check AUTHORITY section
        if response.authority:
            print("[*] Checking AUTHORITY section for NS records")
            ns_name = None
            for rrset in response.authority:
                if rrset.rdtype == dns.rdatatype.NS:
                    ns_name = str(rrset[0].target)
                    print(f"[*] Need to resolve NS {ns_name}")
                    # Resolve the NS hostname into an IP using system resolver
                    try:
                        ns_ip = socket.gethostbyname(ns_name)
                        current_server = ns_ip
                        break
                    except Exception as e:
                        print(f"[!] Failed to resolve NS {ns_name}: {e}")
            if ns_name is None:
                print("[!] No usable NS found in AUTHORITY")
                return None, hops
            continue
        
        # 4. If none of the sections help, give up
        print("[!] No further information available, stopping")
        return None, hops


# ==============================
# Example usage
# ==============================
if __name__ == "__main__":
    domain = "www.cs.stanford.edu"
    answer, hops = resolve(domain, "A")
    
    print("\n=== Resolution Result ===")
    if answer:
        print(f"Final Answer for {domain}:")
        print(answer)
    else:
        print("Failed to resolve domain.")
    
    print("\n=== Hop Sequence ===")
    for i, hop in enumerate(hops, 1):
        print(f"{i}. {hop}")

