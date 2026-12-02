#!/usr/bin/env bash
# Fills a fresh bank-platform server with a demo customer (asha) so screenshots and videos have something to show.
#   BASE=localhost:18080 ADMIN_TOKEN=... bash capture/seed.sh
set -eu
B=${BASE:-localhost:18080}
ADMIN=${ADMIN_TOKEN:-aaaaaaaaaaaaaaaabbbbbbbbbbbbbbbb}
EMAIL=asha@example.com
PASSWORD="correct horse battery staple"
MPIN=482915
H='content-type: application/json'
A="Authorization: Bearer $ADMIN"
field() { sed -E 's/.*"'"$1"'":"?([^",}]*).*/\1/'; }

curl -s -o /dev/null -X POST $B/auth/register -H "$H" -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}"
T=$(curl -s -X POST $B/auth/login -H "$H" -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}" | field token)
U="Authorization: Bearer $T"
SAV=$(curl -s -X POST $B/accounts -H "$H" -H "$U" -d '{"owner":"Everyday savings","currency":"INR"}' | field id)
sleep 1  # accounts are listed by creation second, so a gap keeps the order the same every time
TRV=$(curl -s -X POST $B/accounts -H "$H" -H "$U" -d '{"owner":"Travel fund","currency":"USD"}' | field id)
sleep 1
SPD=$(curl -s -X POST $B/accounts -H "$H" -H "$U" -d '{"owner":"Rent and bills","currency":"INR"}' | field id)
curl -s -o /dev/null -X POST $B/accounts/$SAV/deposit -H "$H" -H "$A" -d '{"amount_minor":18450000}'
curl -s -o /dev/null -X POST $B/accounts/$TRV/deposit -H "$H" -H "$A" -d '{"amount_minor":125000}'
curl -s -o /dev/null -X POST $B/accounts/$SPD/deposit -H "$H" -H "$A" -d '{"amount_minor":4200000}'
curl -s -o /dev/null -X POST $B/transfers -H "$H" -H "$U" -d "{\"from\":\"$SAV\",\"to\":\"$SPD\",\"amount_minor\":1500000,\"idempotency_key\":\"seed-1\"}"
curl -s -o /dev/null -X POST $B/transfers -H "$H" -H "$U" -d "{\"from\":\"$SPD\",\"to\":\"$SAV\",\"amount_minor\":250000,\"idempotency_key\":\"seed-2\"}"
curl -s -o /dev/null -X POST $B/accounts/$SAV/deposit -H "$H" -H "$A" -d '{"amount_minor":75000}'
curl -s -o /dev/null -X PUT $B/auth/mpin -H "$H" -H "$U" -d "{\"password\":\"$PASSWORD\",\"mpin\":\"$MPIN\"}"
echo "seeded: savings=$SAV travel=$TRV bills=$SPD"
