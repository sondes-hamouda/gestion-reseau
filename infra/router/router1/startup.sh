#!/bin/sh

echo 1 > /proc/sys/net/ipv4/ip_forward

# Reset iptables nat table (optionnel)
iptables -t nat -F

# NAT pour sortir vers Internet (infra_net, eth0)
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# Routes statiques vers les sous-réseaux derrière fw1 et fw2
ip route add 10.0.1.0/24 via 10.0.1.2 dev eth1
ip route add 10.0.2.0/24 via 10.0.2.20 dev eth2

exec /bin/sh
