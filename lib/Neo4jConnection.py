from neo4j import GraphDatabase, Record
import os
import uuid
import json
import hashlib
from operator import itemgetter


uri = os.environ['NEO4J_URI'] if os.environ.get('NEO4J_URI') is not None else "bolt://ifrit.fr:7687"
username = os.environ['NEO4J_USERNAME'] if os.environ.get('NEO4J_USERNAME') is not None else "neo4j"
password = os.environ['NEO4J_PASSWORD'] if os.environ.get('NEO4J_PASSWORD') is not None else "Qsdr#~12"

""" 
match (a)
WHERE COUNT { (a)-[]-() } = 0
return a

MATCH (a:Point) With a Match (b:Point{longitude:a.longitude, latitude: a.latitude}) WHERE a.uid<>b.uid set  b.uid = a.uid
"""

class Neo4jConnection:
    def __init__(self, lang="frFR"):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))

    def get_paths(self):
        q = """
            Match (a:Point)-[r:Chemin]->(b:Point) RETURN r.uid, r.nom, 
                  collect({d:sqrt((a.latitude*a.latitude + (a.longitude + 32)*(a.longitude + 32))), a:{uid: a.uid, lngLat:{lng:a.longitude, lat:a.latitude}}, b: {uid: b.uid, lngLat:{lng:b.longitude, lat:b.latitude}}})
            """


        result = self.driver.execute_query(
            q,
            database_="neo4j"
        )

        points = {}
        chemins = {}
        relations = []

        if len(result.records) > 0:
            try:
                for record in result.records:
                    if isinstance(record, Record):
                        (uid, nom, pts) = record
                        if chemins.get(uid) == None:
                            chemins[uid] = {
                                "uid": uid,
                                "nom": nom
                            }

                        pts = sorted(pts, key=itemgetter('d'))
                        for p in pts:
                            a = p["a"]
                            if points.get(a["uid"]) == None:
                                points[a["uid"]] = {
                                    "lngLat": a["lngLat"],
                                    "uid": a["uid"],
                                    "path": uid
                                }

                            b = p["b"]
                            if points.get(b["uid"]) == None:
                                points[b["uid"]] = {
                                    "lngLat":  b["lngLat"],
                                    "uid": b["uid"],
                                    "path": uid
                                }
                            relations.append({
                                "type": "normal",
                                "a": a["uid"],
                                "b": b["uid"],
                                "nom": nom,
                                "uid": uid
                            })

            except Exception as ee:
                return {}

        q = """
            Match (a:Point)-[r:Child]-(b:Point) RETURN a, r, b
            """
        result = self.driver.execute_query(
            q,
            database_="neo4j"
        )
        if len(result.records) > 0:
            try:
                for record in result.records:
                    if isinstance(record, Record):
                        (a, r, b) = record
                        if points.get(a["uid"]) == None:
                            points[a["uid"]] = {
                                "lngLat": a["lngLat"],
                                "uid": a["uid"],
                                "path": uid
                            }
                        if points.get(b["uid"]) == None:
                            points[b["uid"]] = {
                                "lngLat": b["lngLat"],
                                "uid": b["uid"],
                                "path": uid
                            }
                        relations.append({
                            "type": "child",
                            "a": a["uid"],
                            "b": b["uid"],
                            "nom": r["nom"],
                            "uid": r["uid"]
                        })
            except Exception as ee:
                None
        return {
            "paths": chemins,
            "points": points,
            "relations": relations
        }


    def get_roads_(self):
        q = """
        Match (a:Point)<-[r:Chemin]-(b) RETURN r.uid, r.nom, 
            collect({label:a.nom, begin:{uid: a.uid, lngLat:{lng:a.longitude, lat:a.latitude}}, end: {uid: b.uid, lngLat:{lng:b.longitude, lat:b.latitude}}})
        """
        result = self.driver.execute_query(
            q,
            database_="neo4j"
        )
        r = []

        for records in result:
            try:
                for record in records:
                    if isinstance(record, Record):
                        chemin = {
                            "uid": record[0],
                            "nom": record[1],
                            "segments":  record[2],
                        }

                        segments = []
                        done = {}
                        for point in chemin["segments"]:
                            str1 = json.dumps(point["begin"]) + json.dumps(point["end"])
                            m1 = hashlib.md5()
                            m1.update(str1.encode('UTF-8'))
                            m1 = m1.hexdigest()

                            str2 = json.dumps(point["end"]) + json.dumps(point["begin"])
                            m2 = hashlib.md5()
                            m2.update(str2.encode('UTF-8'))
                            m2 = m2.hexdigest()

                            if done.get(m1) == None and done.get(m2) == None and not (m2 == m1) and not(json.dumps(point["begin"]["lngLat"]) == json.dumps(point["end"]["lngLat"])):
                                done[m1] = str1
                                done[m2] = str2
                                segments.append(point)
                        chemin["segments"] = segments
                        r.append(chemin)
            except Exception as ee:
                continue
        return r

    def remove_road(self, uid):
        q = """
                Match (a:Point)-[r:Chemin{uid: $uid}]-(b) return a, r, b
                """
        result = self.driver.execute_query(
            q,
            uid=uid,
            database_="neo4j"
        )
        print(result)

        try:
            q = """
                Match (a:Point)<-[r:Chemin{uid: $uid}]-(b) delete r
                """
            r = self.driver.execute_query(
                q,
                uid=uid,
                database_="neo4j"
            )
        except Exception as ex:
            print(ex)
        for records in result:
            try:
                for record in records:
                    if isinstance(record, Record):
                        (a, r, b) = record
                        print(a, r, b)


                        try:
                            q = f"""MATCH (a:Chemin) where elementId(a)=$id DETACH DELETE a"""
                            r = self.driver.execute_query(
                                q,
                                database_="neo4j",
                                id=a.id
                            )
                        except Exception as ex:
                            continue

                        try:
                            q = f"""MATCH (b:Chemin) where elementId(b)=$id DETACH DELETE b"""
                            r = self.driver.execute_query(
                                q,
                                database_="neo4j",
                                id=b.id
                            )
                        except Exception as ex:
                            continue


            except Exception as ee:
                continue
        return []

    def remove_node(self, uid):
        q = """
           Match (a:Point{uid: $uid})-[r]-(b) delete r, a
           """
        try:
            r = self.driver.execute_query(
                q,
                uid=uid,
                database_="neo4j"
            )
        except Exception as ex:
            print(ex)

    def remove_path(self, uid):
        q = """
           Match (a)-[r:Chemin{uid: $uid}]-(b) WHERE r.uid=$uid
           OPTIONAL Match (a)-[s:Child]-(k)
            OPTIONAL Match (b)-[d:Child]-(v)
           delete r, s, a, b
           """
        try:
            r = self.driver.execute_query(
                q,
                uid=uid,
                database_="neo4j"
            )
        except Exception as ex:
            print(ex)

    def remove_segment(self, uid, uid_begin, uid_end):
        q = """
                Match (a:Point{uid: $uid_begin})-[r:Chemin{uid: $uid}]-(b{uid: $uid_end}) return a, r, b
                """
        result = self.driver.execute_query(
            q,
            uid=uid,
            uid_begin=uid_begin,
            uid_end=uid_end,
            database_="neo4j"
        )
        print(result)

        try:
            q = """
                Match (a:Point{uid:$uid1})<-[r:Chemin{uid: $uid}]-(b:Point{uid:$uid2}) delete r
                """
            r = self.driver.execute_query(
                q,
                uid=uid,
                uid1=uid_begin,
                uid2=uid_end,
                database_="neo4j"
            )
        except Exception as ex:
            print(ex)

        try:
            q = """MATCH (a:Point{uid: $uid_begin})  DELETE a"""
            r = self.driver.execute_query(
                q,
                database_="neo4j",
                uid_begin=uid_begin
            )
        except Exception as ex:
            None

        try:
            q = """MATCH (a:Point{uid: $uid_end})  DELETE a"""
            r = self.driver.execute_query(
                q,
                database_="neo4j",
                uid_end=uid_end
            )
        except Exception as ex:
            None

        return []

    def add_roads(self, datas):

        for path in datas["paths"]:

            if path.get("renew") == True and path.get("uid") != None:
                self.remove_path(path["uid"])

            uid = str(uuid.uuid4())
            if path.get("uid") != None:
                uid = path["uid"]
            else:
                path["uid"] = uid

            q = """
                MERGE (a:Path{ uid: $uid})
                    ON CREATE
                        SET a.uid=$uid, a.nom=$nom
                    ON MATCH 
                        SET a.nom=$nom
                """
            result = self.driver.execute_query(q,
                database_="neo4j",
                uid=uid,
                nom=path["nom"]
            )

            q = """
                   OPTIONAL Match (a)-[r:Chemin{uid: $uid}]-(b)
                   OPTIONAL Match (c)-[s:Child{uid: $uid}]-(d)
                       SET r.nom=$nom, s.nom=$nom
                   """
            result = self.driver.execute_query(q,
                       database_="neo4j",
                       uid=uid,
                       nom=path["nom"]
                       )

        for point in datas["points"]:
            uid = str(uuid.uuid4())
            if point.get("uid") != None:
                uid = point["uid"]
            else:
                point["uid"] = uid
            q = """
                MERGE (a:Point{ uid: $uid})
                    ON CREATE
                        SET a.uid=$uid, a.longitude = $longitude, a.latitude = $latitude
                    ON MATCH 
                            SET a.uid=$uid, a.longitude = $longitude, a.latitude = $latitude
                """
            result = self.driver.execute_query(
                q,
                database_="neo4j",
                uid=uid,
                longitude=point["lngLat"]["lng"],
                latitude=point["lngLat"]["lat"]
            )



        for relation in datas["relations"]:
            type = "Chemin"
            if relation["type"] == "child":
                type = "Child"
            q = """
            MATCH (a:Point{uid: $uid_a})-[r:"""+type+"""{uid: $uid_r}]-(b:Point{uid:$uid_b}) return a, r, b
            """
            uid_a = datas["points"][relation["a"]]["uid"]
            uid_b = datas["points"][relation["b"]]["uid"]
            uid_r = datas["paths"][relation["uid"]]["uid"]
            result = self.driver.execute_query(q,
               database_="neo4j",
               uid_a=uid_a,
               uid_b=uid_b,
               uid_r=uid_r
               )
            if len(result.records) > 0:
                (a,r, b) = result.records[0]
            else:
                q = """
                    MATCH (a:Point{uid: $uid_a}), (b:Point{uid:$uid_b}) CREATE (a)-[r:"""+type+"""{uid: $uid_r, nom:$nom}]->(b)
                    """
                result = self.driver.execute_query(q,
                                                   database_="neo4j",
                                                   uid_a=uid_a,
                                                   uid_b=uid_b,
                                                   uid_r=uid_r,
                                                   nom=relation["nom"]
                                                   )
    #MATCH (a:Object3D {uid: 'a421fe75-a85e-4b76-a3d2-6e9ead33874e'})-[r*]-(k:Point)-[x*]-(b:Object3D {uid: '07a2b96c-0364-47c4-bfbf-1cd268966580'}) RETURN r, a, b, k, x
    #MATCH (a:Object3D {uid: '2a3ab57b-e789-4566-b2bc-4b850cd96de6'})-[r*]-(:Point)-[x*]-(c:Object3D) return a, c

    def get_caravanserails_list(self, uid, offset=0):
        q = """
        MATCH (a:Object3D {uid: $uid})-[x*]-(:Point)-[*]-(c:Object3D) return c.uid, count(x) as n order by n LIMIT 5
        """
        ret = self.driver.execute_query(q, database_="neo4j", uid=uid)
        list = []
        if len(ret.records) > 0:
            for r in ret.records:
                (uid, nb) = r
                list.append(({"uid": uid, nb: nb}))

        return list


    def link_object3D(self, uid, point, path):
        q = """
               MATCH (a:Object3D{ uid: $uid})-[r:Chemin]-(p:Point)
                   delete r
               """
        self.driver.execute_query(q, database_="neo4j", uid=uid)

        q = """
               MATCH (a:Object3D{ uid: $uid}), (b:Point{uid: $point})
                  MERGE (a)-[:Chemin{uid:$path}]->(b)
               """
        try:
            self.driver.execute_query(q, database_="neo4j", uid=uid, point=point, path=path)
        except Exception as ex:
            print(ex)

    def update_object3D(self, uid, position):
        q = """
        MATCH (a:Object3D{ uid: $uid}) 
            SET a.longitude = $longitude, a.latitude = $latitude
        """
        result = self.driver.execute_query(
            q,
            database_="neo4j",
            uid=uid,
            longitude=position["lng"],
            latitude=position["lat"])

    def add_object3D(self, uid, mesh3D_id, position):
        q = """
        MERGE (a:Object3D{ uid: $uid, mesh3D_id: $mesh3D_id, longitude: $longitude, latitude: $latitude})
        """

        self.driver.execute_query(
            q,
            database_="neo4j",
            uid=uid,
            mesh3D_id=mesh3D_id,
            longitude=position["lng"],
            latitude = position["lat"])



    def add_roads_(self, datas):

        for road in datas:
            uid = str(uuid.uuid4())
            road_not_exist = True
            if road.get("uid") != None:
                uid = road["uid"]
                road_not_exist = False
            position = 0

            road["uid"] = uid
            for point in road["segments"]:

                if point.get("end")== None:
                    continue
                if point.get("begin")== None:
                    continue



                if point["begin"].get("uid") == None:
                    point["begin"]["uid"] = str(uuid.uuid4())
                    road_not_exist = True

                if point["end"].get("uid") == None:
                    point["end"]["uid"] = str(uuid.uuid4())
                    road_not_exist = True

                q = """
                       OPTIONAL MATCH (a:Point{ longitude: $longitude1, latitude: $latitude1}) 
                       OPTIONAL MATCH (b:Point{ longitude: $longitude2, latitude: $latitude2}) return a, b
                       """
                result = self.driver.execute_query(
                    q,
                    database_="neo4j",
                    nom=road["label"],
                    longitude1=point["begin"]["lngLat"]["lng"],
                    latitude1=point["begin"]["lngLat"]["lat"],
                    uid1=point["begin"]["uid"],
                    longitude2=point["end"]["lngLat"]["lng"],
                    latitude2=point["end"]["lngLat"]["lat"],
                    uid2=point["end"]["uid"],
                    uid=uid
                )

                if len(result.records) > 0:
                    (a, b) = result.records[0]
                    road_not_exist = False
                    if a != None:
                        if point["begin"]['lngLat']["lng"]==a["longitude"] and point["begin"]['lngLat']["lat"]==a["latitude"]:
                            point["begin"]["uid"] = a["uid"]
                        else:
                            point["end"]["uid"] = a["uid"]

                    if b != None:
                        if point["begin"]['lngLat']["lng"]==b["longitude"] and point["begin"]['lngLat']["lat"]==b["latitude"]:
                            point["begin"]["uid"] = b["uid"]
                        else:
                            point["end"]["uid"] = b["uid"]

                    if b == None or a == None:
                        road_not_exist = True



                if road_not_exist:
                    q = """
                    MERGE (a:Point{ uid: $uid1})
                    MERGE (b:Point{ uid: $uid2})
                    ON CREATE
                        SET a.uid=$uid1, a.nom=$nom, a.longitude = $longitude1, a.latitude = $latitude1,
                            b.uid=$uid2, b.nom=$nom, b.longitude = $longitude2, b.latitude=$latitude2
                        MERGE (a)<-[:Chemin{nom: $nom, uid:$uid}]-(b)
                        
                    ON MATCH 
                        SET a.uid=$uid1, a.nom=$nom, a.longitude = $longitude1, a.latitude = $latitude1,
                            b.uid=$uid2, b.nom=$nom, b.longitude = $longitude2, b.latitude=$latitude2
                    """
                else:
                    q = """
                       MATCH (a:Point{ uid: $uid1}), (b:Point{ uid: $uid2}) 
                           SET a.uid=$uid1, a.nom=$nom, a.longitude = $longitude1, a.latitude = $latitude1,
                               b.uid=$uid2, b.nom=$nom, b.longitude = $longitude2, b.latitude=$latitude2
                       """
                    result = self.driver.execute_query(
                        q,
                        database_="neo4j",
                        nom=road["label"],
                        longitude1=point["begin"]["lngLat"]["lng"],
                        latitude1=point["begin"]["lngLat"]["lat"],
                        uid1=point["begin"]["uid"],
                        longitude2=point["end"]["lngLat"]["lng"],
                        latitude2=point["end"]["lngLat"]["lat"],
                        uid2=point["end"]["uid"],
                        uid=uid
                    )

                    q = """
                    MATCH (a:Point{ uid: $uid1})-[r]-(b:Point{ uid: $uid2}) 
                        SET a.uid=$uid1, a.nom=$nom, a.longitude = $longitude1, a.latitude = $latitude1,
                            b.uid=$uid2, b.nom=$nom, b.longitude = $longitude2, b.latitude=$latitude2,
                            r.nom =$nom
                    """
                result = self.driver.execute_query(
                    q,
                    database_="neo4j",
                    nom=road["label"],
                    longitude1=point["begin"]["lngLat"]["lng"],
                    latitude1=point["begin"]["lngLat"]["lat"],
                    uid1=point["begin"]["uid"],
                    longitude2=point["end"]["lngLat"]["lng"],
                    latitude2=point["end"]["lngLat"]["lat"],
                    uid2=point["end"]["uid"],
                    uid=uid
                )
                if len(result.records) == 0:
                    q = """
                        MATCH (a:Point{ uid: $uid1}), (b:Point{ uid: $uid2}) 
                          CREATE (a)-[d:Chemin{ uid:$uid, nom: $nom}]->(b)
                       """
                    result = self.driver.execute_query(
                        q,
                        database_="neo4j",
                        nom=road["label"],
                        longitude1=point["begin"]["lngLat"]["lng"],
                        latitude1=point["begin"]["lngLat"]["lat"],
                        uid1=point["begin"]["uid"],
                        longitude2=point["end"]["lngLat"]["lng"],
                        latitude2=point["end"]["lngLat"]["lat"],
                        uid2=point["end"]["uid"],
                        uid=uid
                    )

                if position > 0:
                    last = road["segments"][position - 1]
                    if road_not_exist:
                        q = """
                            MATCH (a:Point{ uid: $uid1}),(b:Point{ uid: $uid2}) 
                                CREATE (a)-[d:Chemin{ uid:$uid, nom: $nom}]->(b)
                            """
                    else:
                        q = """
                        MATCH (a:Point{ uid: $uid1})-[r]-(b:Point{ uid: $uid2})
                        SET r.nom=$nom
                        """
                    result = self.driver.execute_query(
                        q,
                        database_="neo4j",
                        nom=road["label"],
                        longitude1=last["begin"]["lngLat"]["lng"],
                        latitude1=point["begin"]["lngLat"]["lat"],
                        uid1=point["begin"]["uid"],
                        longitude2=last["end"]["lngLat"]["lng"],
                        latitude2=last["end"]["lngLat"]["lat"],
                        uid2=last["end"]["uid"],
                        uid=uid
                    )
                position = position +1

        return datas