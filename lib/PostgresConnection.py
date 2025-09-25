import psycopg2
from psycopg2.extras import RealDictCursor

import hashlib
import os
import json
import uuid

connection = os.environ['POSTGRESQL_HOST'] if os.environ.get('POSTGRESQL_HOST') is not None else "ifrit.fr"
class PostgresConnection:
    def __init__(self, lang="frFR"):
        self.conn = psycopg2.connect(database="ifrit",
                                     host=connection,
                                     user="ifrit",
                                     password="Aqw@756",
                                     port=5432)
        self.conn.autocommit=True

    def check_user(self, email, password):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        sql = f""" SELECT * FROM game.users WHERE email=%s"""
        cursor.execute(sql, (email,))
        self.conn.commit()
        user = cursor.fetchone()

        if user == None:
            return None

        hashed_password = hashlib.sha512(password.encode('utf-8') + "870000".encode('utf-8')).hexdigest()

        cursor.close()
        if hashed_password == user["password"]:
            #user["password"] = hashed_password == user["password"]
            return user
        return None

    def check_credential(self, email, password):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        sql = f""" SELECT * FROM game.users WHERE email=%s"""
        cursor.execute(sql, (email,))
        self.conn.commit()
        user = cursor.fetchone()
        cursor.close()

        if user == None:
            return None
        if password == user["password"]:
            #user["password"] = hashed_password == user["password"]
            return user
        return None

    def check_user_jid(self, pseudo, password, domain):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        hashed_password = hashlib.sha512(password.encode('utf-8') + "870000".encode('utf-8')).hexdigest()

        sql = f""" SELECT * FROM game.users WHERE pseudo ilike %s OR email ilike %s"""
        cursor.execute(sql, (pseudo, pseudo + "@%",))
        user = cursor.fetchone()
        self.conn.commit()
        cursor.close()

        if password == user["password"] or hashed_password == user["password"]:
            #user["password"] = hashed_password == user["password"]
            return user
        return None

    def check_user_jid_exist(self, pseudo, domain):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        sql = f""" SELECT * FROM game.users WHERE pseudo ilike %s OR email ilike %s"""
        cursor.execute(sql, (pseudo, pseudo + "@%",))
        user = cursor.fetchone()
        self.conn.commit()
        cursor.close()


        return user

    def get_last_jid_message_date(self, user_id, jid):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM game.user_last_message WHERE id_id=%s AND jid=%s"""
        cursor.execute(sql, (user_id, jid,))
        row = cursor.fetchone()
        self.conn.commit()
        cursor.close()
        self.conn.close()
        if row != None:
            return row["lastupdate"]
        return None

    def get_all_last_jid_message_date(self, user_id):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM game.user_last_message WHERE id_id=%s"""
        cursor.execute(sql, (user_id,))
        all = []
        for a in cursor.fetchall():
            all.append(a)
        self.conn.commit()
        cursor.close()
        return all

    def update_last_jid_message_date(self, user_id, jid, date):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        try:
            sql = f""" INSERT INTO game.user_last_message (id_id, jid, lastupdate) VALUES  ((SELECT id from game.users WHERE email=%s), %s, %s)"""
            cursor.execute(sql, (user_id, jid, date,))
        except Exception as pp:
            self.conn.rollback()
            sql = f""" UPDATE game.user_last_message SET lastupdate=%s WHERE id_id=(SELECT id from game.users WHERE email=%s) AND jid=%s"""
            cursor.execute(sql, (date, user_id, jid,))
        self.conn.commit()
        cursor.close()

    def add_blank_tile(self, x, y, z):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" INSERT INTO world3d.map_tiles (x,y,z,is_blank) VALUES ({x}, {y}, {z}, true) ON CONFLICT ( x, y, z ) DO NOTHING; """
        cursor.execute(sql)
        self.conn.commit()
        cursor.close()
        #self.conn.close()

    def convert_To_Binary(self, filename):
        with open(filename, 'rb') as file:
            data = file.read()
        return data

    def add_png_tile(self, x, y, z, filename):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        file_data = self.convert_To_Binary(filename)
        sql = f""" INSERT INTO world3d.map_tiles (x,y,z,is_blank, png) VALUES ({x}, {y}, {z}, false, %s) ON CONFLICT ( x, y, z ) DO UPDATE SET png=%s; """
        blob = psycopg2.Binary(file_data)
        cursor.execute(sql, (blob, blob))
        self.conn.commit()
        cursor.close()


    def update_object_paramters(self, id, paramters):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)

        sql = """UPDATE world3d.mesh3d set parameters=%s where id=%s; """

        cursor.execute(sql, (json.dumps(paramters), id))
        self.conn.commit()
        cursor.close()

    def get_tile(self, x, y, z):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT is_blank, png FRoM world3d.map_tiles WHERE x={x} AND y={y} AND z={z}; """
        cursor.execute(sql)
        tile = cursor.fetchone()
        self.conn.commit()
        cursor.close()

        if tile == None:
            return (False, None)
        return tile["is_blank"], tile["png"]

    def buy_user_caravanserail_item(self, user_id, caravanserail_id, item_id):
        user_id = int(user_id)
        item_id = int(item_id)
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM game.user_game_items WHERE id_id=%s """
        cursor.execute(sql, (user_id, ))
        user_objects = cursor.fetchone()
        if user_objects == None:
            return 0
        dinar = user_objects["wealth"].get("dinar")
        if dinar == None:
            return 0
        sql = f""" SELECT * FROM world3d.world WHERE uid=%s """
        cursor.execute(sql, (caravanserail_id, ))

        caravanserail = cursor.fetchone()

        try:
            items = caravanserail["properties"].get("items")
            if items == None:
                return 0
            for item in items:
                if item["id"] == item_id:
                    dinar = dinar - item["prix"]
                    user_objects["wealth"]["dinar"] = dinar
                    if user_objects["items"].get(str(item_id))==None:
                        user_objects["items"][str(item_id)] = {
                            'id': item_id,
                            'nom': item["nom"],
                            "nb": 1
                        }
                    else:
                        user_objects["items"][str(item_id)]["nb"] = user_objects["items"][str(item_id)]["nb"] + 1
                    sql = f""" UPDATE game.user_game_items SET wealth=%s, items=%s WHERE  id_id=%s """
                    cursor.execute(sql, (json.dumps(user_objects["wealth"]), json.dumps(user_objects["items"]), user_id, ))
                    self.conn.commit()
                    return dinar, user_objects["items"]
        except:
            return dinar

    def sell_user_caravanserail_item(self, user_id, caravanserail_id, item_id):
        user_id = int(user_id)
        item_id = int(item_id)
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM game.user_game_items WHERE id_id=%s """
        cursor.execute(sql, (user_id, ))
        user_objects = cursor.fetchone()
        if user_objects == None:
            return 0
        dinar = user_objects["wealth"].get("dinar")
        if dinar == None:
            return 0
        sql = f""" SELECT * FROM world3d.world WHERE uid=%s """
        cursor.execute(sql, (caravanserail_id, ))

        caravanserail = cursor.fetchone()

        try:
            items = caravanserail["properties"].get("items")
            if items == None:
                return 0
            for item in items:
                if item["id"] == item_id:

                    if user_objects["items"].get(str(item_id))!=None and user_objects["items"][str(item_id)]["nb"] > 0:
                        dinar = dinar + item["prix"]
                        user_objects["items"][str(item_id)]["nb"] = user_objects["items"][str(item_id)]["nb"] - 1
                    items = {}
                    for item in user_objects["items"]:
                        it = user_objects["items"][item]
                        if it["nb"] > 0:
                            items[item] = user_objects["items"][item]

                    user_objects["items"] = items
                    user_objects["wealth"]["dinar"] = dinar
                    sql = f""" UPDATE game.user_game_items SET wealth=%s, items=%s WHERE  id_id=%s """
                    cursor.execute(sql, (json.dumps(user_objects["wealth"]), json.dumps(user_objects["items"]), user_id, ))
                    self.conn.commit()
                    return dinar, user_objects["items"]
        except:
            return dinar

    def get_user_caravanserail(self, id):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM world3d.users WHERE id_id=%s """
        cursor.execute(sql, (id))
        row = cursor.fetchone()
        self.conn.commit()
        cursor.close()
        if row == None:
            return None

        return row["source_id"]

    def get_users_in_caravanserail(self, uid):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        users = []
        if uid != None:
            sql = f""" SELECT gu.* FROM "world3d"."users" as wu JOIN "game"."users" as gu on gu.id = wu.id_id WHERE source_id='{uid}' """
            cursor.execute(sql)

            for user in  cursor.fetchall():
                user["password"] = ""
                users.append(user)
        self.conn.commit()
        cursor.close()
        return users

    def add_object3D(self, mesh3D_id, position, parameters={}):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"INSERT INTO world3d.world (mesh3D_id, position, parameters) VALUES (%s, ST_MakePoint(%s, %s), %s) RETURNING uid;"
        cursor.execute(sql,(mesh3D_id, position["lng"], position["lat"],  (json.dumps(parameters))))
        self.conn.commit()
        row = cursor.fetchone()
        self.conn.commit()
        cursor.close()
        return row["uid"]

    def add_game_item(self, csv_row_item):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"INSERT INTO game.items (nom, provenance, position, prix) VALUES (%s, %s, ST_MakePoint(%s, %s), %s) RETURNING id;"
        cursor.execute(sql,(csv_row_item[0], csv_row_item[1], csv_row_item[3], csv_row_item[2],  csv_row_item[4]))
        self.conn.commit()
        row = cursor.fetchone()
        cursor.close()
        return row["id"]

    def get_items(self):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"SELECT *, ST_AsGeoJSON(position::geometry) as lnglat FROM game.items"
        cursor.execute(sql)


        ret = []
        for r in cursor.fetchall():
            coord = json.loads(str(r.get("lnglat")))
            r["lnglat"] = {
                "lng": coord["coordinates"][0],
                "lat": coord["coordinates"][1]
            }

            data = {}
            for x in r:
                if x == "creation" or x == "last_update":
                    data[x] = r[x].strftime("%Y-%m-%dT%H:%M:%SZ")
                    continue
                data[x] = r[x]
            ret.append(data)
        self.conn.commit()
        cursor.close()
        return ret

    def get_caravanserails(self):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"SELECT *, ST_AsGeoJSON(position::geometry) as lnglat  FROM world3d.world WHERE is_caravanails = true"
        cursor.execute(sql)
        ret = []
        for row in cursor.fetchall():
            r = dict(row)
            if r.get("lnglat"):
                coord = json.loads(str(r.get("lnglat")))
                r["lnglat"] = {
                    "lng": coord["coordinates"][0],
                    "lat": coord["coordinates"][1]
                }
            ret.append(r)
        self.conn.commit()
        cursor.close()
        return ret

    def update_caravanserails_items(self, uid, props):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"UPDATE world3d.world SET properties=%s where uid=%s;"
        cursor.execute(sql, (json.dumps(props), uid,))
        self.conn.commit()
        cursor.close()

    def get_user_items(self, id):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FROM game.user_game_items WHERE id_id=%s """
        cursor.execute(sql, (id))
        row = cursor.fetchone()
        self.conn.commit()
        cursor.close()
        if row == None:
            return None

        return {"wealth":row["wealth"], "ifrits":row["ifrits"], "items":row["items"]}


    def update_object3D(self, uid, position, parameters={}):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f"UPDATE world3d.world SET position=ST_MakePoint(%s, %s), parameters=%s where uid=%s;"
        cursor.execute(sql, (position["lng"], position["lat"],json.dumps(parameters), uid))
        self.conn.commit()
        cursor.close()
        #row = cursor.fetchone()
        return uid

    def get_worlds_objects(self, uids, offset=0, limit=None):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        if len(uids) > 0:
            sql = f""" SELECT world3d.world.*, ST_AsGeoJSON(position::geometry) as lnglat, 
                json_build_object('id', mesh3d.id, 'nom', nom, 'filename', filename, 'type', type, 'animation', animation, 'parameters', world3d.mesh3d.parameters) as mesh3d 
            FRoM world3d.world JOIN world3d.mesh3d ON world3d.mesh3d.id=world3d.world.mesh3d_id WHERE uid in ({', '.join(uids)}); """
        else:
            sql = f""" SELECT world3d.world.*, ST_AsGeoJSON(position::geometry) as lnglat, 
                            json_build_object('id', mesh3d.id, 'nom', nom, 'filename', filename, 'type', type, 'animation', animation, 'parameters', world3d.mesh3d.parameters) as mesh3d 
                        FRoM world3d.world JOIN world3d.mesh3d ON world3d.mesh3d.id=world3d.world.mesh3d_id WHERE type='Caravanserail'; """
        cursor.execute(sql)
        hash = {}
        for row in cursor.fetchall():
            r = dict(row)
            if r.get("lnglat"):
                coord = json.loads(str(r.get("lnglat")))
                r["lnglat"] = {
                    "lng": coord["coordinates"][0],
                    "lat": coord["coordinates"][1]
                }
            hash[r["uid"]] = r
        ret = []
        if len(uids) > 0:
            for uid in uids:
                uid = uid.replace('"', "").replace("'", "")
                ret.append(hash[uid])
        else:
            for h in hash:
                ret.append(hash[h])
        self.conn.commit()
        cursor.close()
        return ret

    def get_worlds(self, offset=0, limit=None):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT world3d.world.*, ST_AsGeoJSON(position::geometry) as lnglat, 
            json_build_object('id', mesh3d.id, 'nom', nom, 'filename', filename, 'type', type, 'animation', animation, 'parameters', world3d.mesh3d.parameters) as mesh3d 
        FRoM world3d.world JOIN world3d.mesh3d ON world3d.mesh3d.id=world3d.world.mesh3d_id WHERE id_decore=true; """
        cursor.execute(sql)
        ret = []
        for row in cursor.fetchall():
            r = dict(row)
            if r.get("lnglat"):
                coord = json.loads(str(r.get("lnglat")))
                r["lnglat"] = {
                    "lng": coord["coordinates"][0],
                    "lat": coord["coordinates"][1]
                }
            ret.append(r)
        self.conn.commit()
        cursor.close()
        return ret


    def get_meshs(self, offset=0, limit=None):
        cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        sql = f""" SELECT * FRoM world3d.mesh3d ORDER BY type, nom; """
        cursor.execute(sql)
        ret = {}
        for row in cursor.fetchall():
            r = dict(row)
            if ret.get(r["type"]) == None:
                ret[r["type"]] = []
            ret[r["type"]].append(r)
        self.conn.commit()
        cursor.close()
        return ret




    def close(self):
        self.conn.close()