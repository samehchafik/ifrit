import csv
from datetime import datetime, timezone
from lib.PostgresConnection import PostgresConnection
import random
import geopy.distance
from PIL import Image
import json
import os
from lib.RoomManager import RoomManager, RoomPresenceChecker
import hashlib
import threading
import asyncio

def create_game_items():
    p = PostgresConnection()

    with open('./www/produits/produits.csv') as csv_file:
        csv_reader = csv.reader(csv_file, delimiter=',')
        for row in csv_reader:
            row[2] = float(row[2])
            row[3] = float(row[3])
            row[4] = float(row[4])
            p.add_game_item(row)
            print(row)

def get_item_prix_factor(p1, p2):
    dist = geopy.distance.geodesic((p1["lat"], p1["lng"]), (p2["lat"], p2["lng"])).km
    return 1+dist / 1000

def get_random(lnglat, items):
    h = {}
    for i in range(0, 10):
        n = random.randrange(0, len(items))
        while h.get(n) != None:
            n = random.randrange(0, len(items))
        h[n] = items[n]
    r = []
    for n in h:
        d = h[n]
        d["lastupdate"] = datetime.now(timezone.utc).isoformat()
        fact = get_item_prix_factor(lnglat, d["lnglat"]);
        d["prix"] = fact*d["prix"]
        r.append(d)
    return r


def create_caravanserail_items():
    p = PostgresConnection()
    items = p.get_items()
    for c in p.get_caravanserails():
        if c['properties'] == None:
            c['properties'] = {

            }
        c['properties'] = {
            "items": get_random(c["lnglat"], items)
        }
        p.update_caravanserails_items(c['uid'], c['properties'])
        print(c)



def split_image_icone():

    image_path = "./www/produits/produits.png"  # Remplace par ton chemin réel
    image = Image.open(image_path)

    # Charger les coordonnées depuis le JSON
    with open("./www/produits/produits_coordonnees.json", "r", encoding="utf-8") as f:
        coords = json.load(f)

    # Créer un dossier pour les icônes découpées
    output_folder = "./www/produits/icones_produits"
    os.makedirs(output_folder, exist_ok=True)

    # Découper et sauvegarder chaque icône
    y  = 0
    w = h = 205
    for j in range(0, 7):
        x = 0
        for i in range(0, 5):
            icone = image.crop((x, y, x + w, y + h))
            nom_fichier = f"{i + 1}-{j + 1}.png"
            icone.save(os.path.join(output_folder, nom_fichier))
            x = x + w
        y = y + h










hashed_password = hashlib.sha512("Narri2IFrit'S".encode('utf-8') + "870000".encode('utf-8')).hexdigest()
print(hashed_password)
#split_image_icone()
def main():
    room_jid = "monde@conference.ifrit.fr"
    member_jid = "alexia@ifrit.fr"
    xmpp = RoomManager(room_jid, member_jid)
    xmpp.connect()
    asyncio.get_event_loop().run_until_complete(xmpp.disconnected)
    m = RoomPresenceChecker(room_jid)
    m.connect()
    asyncio.get_event_loop().run_until_complete(m.disconnected)

    print(m)



if __name__ == "__main__":
    create_caravanserail_items()
    #main()


























