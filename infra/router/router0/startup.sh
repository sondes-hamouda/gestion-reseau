#!/bin/sh

# Activer le forwarding IP
echo 1 > /proc/sys/net/ipv4/ip_forward

# Vider les règles NAT existantes
iptables -t nat -F

# Faire du NAT (masquerading) sur la sortie vers Internet (supposons eth0)
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# Accepter le forwarding de tout le trafic venant de l’interface interne vers l’interface externe
iptables -P FORWARD ACCEPT

exec /bin/sh

