#!/usr/bin/env python3

import sys
import psycopg2
import hashlib

def log(msg):
    with open("/tmp/prosody_auth.log", "a") as f:
        f.write(msg + "\n")

def read_input():
    line = sys.stdin.readline().strip()
    return line

def send_response(success):
    sys.stdout.write("1\n" if success else "0\n")
    sys.stdout.flush()

try:
    conn = psycopg2.connect(dbname="ifrit", user="ifrit", password="Aqw@756", host="localhost")
    cursor = conn.cursor()

    while True:
        line = read_input()
        if not line:
            continue

        log(f"Received: {line}")
        parts = line.strip().split(":")
        if len(parts) < 3:
            send_response(False)
            continue

        command, username, domain = parts[:3]
        password = parts[3] if command == "auth" and len(parts) >= 4 else None

        if command == "auth":
            cursor.execute("SELECT password FROM game.users WHERE pseudo ilike %s", (username,))
            result = cursor.fetchone()
            if result:
                hashed_input = hashlib.sha512(password.encode('utf-8') + b"870000").hexdigest()
                send_response(result[0] == hashed_input)
            else:
                send_response(False)

        elif command == "isuser":
            cursor.execute("SELECT 1 FROM game.users WHERE pseudo = %s", (username,))
            result = cursor.fetchone()
            send_response(bool(result))
        else:
            send_response(False)

except Exception as e:
    log(f"ERROR: {e}")
    send_response(False)
