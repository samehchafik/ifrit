from flask import Flask, json, request, send_from_directory, send_file, session
from flask_socketio import SocketIO, emit
from flask_compress import Compress
import os
import threading
import asyncio
import urllib.request
from io import StringIO
import uuid
import hashlib
from lib.PostgresConnection import PostgresConnection
from lib.Neo4jConnection import Neo4jConnection
from lib.RoomManager import RoomManager
from PIL import Image
import requests
from io import BytesIO


app = Flask(__name__, static_folder='./www')
Compress(app)
socketio = SocketIO(app)
socketio.init_app(app, cors_allowed_origins="*")
app.config["SECRET_KEY"] = "changemet"
app.config['SESSION_COOKIE_NAME'] = 'TEXT-GENERATION'
app.config["SESSION_PERMANENT"] = True
#app.config['SESSION_TYPE'] = 'filesystem'

rest_methods = ["GET", "POST", "DELETE", "PUT"]

connextion4Tiles = PostgresConnection()

@app.route('/tiles/<z>/<x>/<y>.png', methods=['GET'])
def event_get_tiles(z, x, y):
    image_file = os.path.dirname(os.path.realpath(__file__)) + f"/www/tiles/{str(z)}/tile-{str(z)}-{str(x)}-{str(y)}.png"
    if os.path.exists(image_file):
        return (send_file(image_file, mimetype='image/png'), 200, get_basic_headers())

    image_file = os.path.dirname(os.path.realpath(__file__)) + f"/www/tmp/black.png"
    if not os.path.exists(image_file):
       # return (send_file(image_file, mimetype='image/png'), 200, get_basic_headers())
        image = Image.new(mode="RGB", size=(256, 256))
        image.save(image_file)
    return (send_file(image_file, mimetype='image/png'), 200, get_basic_headers())


def get_image(z, x, y):
    #image_url = f"https://a.tile.openstreetmap.org/{z}/{x}/{y}.png"
    image_url = f"https://api.maptiler.com/tiles/satellite-v2/{z}/{x}/{y}.jpg?key=vhlXPAkOqVvcfZalw75z"
    try:
        req = requests.get(image_url, headers={
            "X-Requested-With": "1001",
            "Accept": "image/webp,*/*",
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",

        })
        #sleep(0.005)
        print("get_image status: " + str(req.status_code))
        if req.status_code == 200:
            return req.content
        else:
            print("get_image: " + image_url)
            print(req.content)
            return None
    except Exception as e:
        print(e)
        return None

@app.route('/maptiler/<z>/<x>/<y>.jpg', methods=['GET'])
def event_get_maptiler_tiles(z, x, y):
    image_mask_file = os.path.dirname(os.path.realpath(__file__)) + f"/tiles/datas/mask/splitings/{str(z)}/tile-{str(z)}-{str(x)}-{str(y)}.png"

    image_file_directory = os.path.dirname(os.path.realpath(__file__)) + f"/www/tiles/images/"
    if not os.path.exists(image_file_directory):
        os.makedirs(image_file_directory)

    image_source_file_directory = image_file_directory + "sources/"
    if not os.path.exists(image_file_directory):
        os.makedirs(image_source_file_directory)

    image_file_directory = image_file_directory + f"{z}/"
    if not os.path.exists(image_file_directory):
        os.makedirs(image_file_directory)

    image_source_file_directory = image_source_file_directory + f"{z}/"
    if not os.path.exists(image_source_file_directory):
        os.makedirs(image_source_file_directory)

    image_file = image_file_directory + f"tile-{str(z)}-{str(x)}-{str(y)}.jpg"

    image_file_source = image_source_file_directory + f"tile-{str(z)}-{str(x)}-{str(y)}.jpg"

    image_black_file = os.path.dirname(os.path.realpath(__file__)) + f"/www/tmp/black.png"

    (is_blank, mask_png_data) = connextion4Tiles.get_tile(x, y, z)
    if is_blank:
        image_mask_file = os.path.dirname(os.path.realpath(__file__)) + f"/tiles/datas/mask/blank.png"


    if is_blank or not mask_png_data==None or os.path.exists(image_mask_file):
        if os.path.exists(image_file):
            return (send_file(image_file, mimetype='image/jpg'), 200, get_basic_headers())

        if not os.path.exists(image_file_source):
            img = get_image(z, x, y)
            if not img == None:
                with open(image_file_source, 'wb') as handler:
                    handler.write(img)
            else:
                return (send_file(image_black_file, mimetype='image/jpg'), 200, get_basic_headers())
                #return (f"erreur impossible de charger {image_file}", 500, get_basic_headers())

        image = Image.open(image_file_source)
        image = image.convert('RGBA')
        if not mask_png_data == None:
            file_data = BytesIO(mask_png_data)
            mask = Image.open(file_data)

        else:
            mask = Image.open(image_mask_file)
        mask = mask.resize(size=image.size, resample=Image.Resampling.LANCZOS)
        image = Image.alpha_composite(image, mask)
        image = image.convert('RGB')
        image.save(image_file, quality=95)
        return (send_file(image_file, mimetype='image/png'), 200, get_basic_headers())
    else:
        print(f"Image {image_mask_file} n'extiste pas")
        return (send_file(image_black_file, mimetype='image/png'), 200, get_basic_headers())



@app.route('/prosody/auth/check_password', methods=['GET'])
def event_service_prosody_check_password():
    if request.args is None:
        return ("false", 500, get_basic_headers())

    user = ""
    if "user" in request.args:
        user = request.args["user"]
    else:
        return ("false", 500, get_basic_headers())
    password = ""
    if "pass" in request.args:
        password = request.args["pass"]
    else:
        return ("false", 500, get_basic_headers())

    server = ""
    if "server" in request.args:
        server = request.args["server"]
    else:
        return ("false", 500, get_basic_headers())

    p = PostgresConnection()
    u = p.check_user_jid(user, password, server)
    p.close()
    return ("true" if u is not None else "false", 200, get_basic_headers())

@app.route('/prosody/auth/user_exists', methods=['GET'])
def event_service_prosody_user_exists():
    if request.args is None:
        return ("false", 500, get_basic_headers())

    user = ""
    if "user" in request.args:
        user = request.args["user"]
    else:
        return ("false", 500, get_basic_headers())

    server = ""
    if "server" in request.args:
        server = request.args["server"]
    else:
        return ("false", 500, get_basic_headers())

    p = PostgresConnection()
    u = p.check_user_jid_exist(user, server)
    p.close()
    return ("true" if u is not None else "false", 200, get_basic_headers())

@app.route('/services/check/login', methods=['POST'])
def event_service_check_login():
    if request.json is None:
        return ({'error': "data json"}, 500, get_basic_headers())

    login = ""
    if "login" in request.json:
        login = request.json["login"]
    else:
        return ({'error': "data json"}, 500, get_basic_headers())
    password = ""
    if "password" in request.json:
        password = request.json["password"]
    else:
        return ({'error': "data json"}, 500, get_basic_headers())
    p = PostgresConnection()
    u = p.check_user(login, password)
    p.close()
    return ({'user': u}, 200, get_basic_headers())

@app.route('/user/items/<id>', methods=['POST'])
def event_get_user_items(id):
    login = request.headers.get('UserEmail')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    password = request.headers.get('UserPass')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    try:
        p = PostgresConnection()
        u = p.check_credential(login, password)
        if u == None:
            p.close()
            return ({'error': "credential"}, 500, get_basic_headers())


        u = p.get_user_items(id)
        p.close()
        return ({'items': u}, 200, get_basic_headers())
    except Exception as ex:
        print(ex)
        return ({'error': str(ex)}, 500, get_basic_headers())


@app.route('/post/remove/node/<uid>', methods=['post'])
def event_service_remove_node(uid):
    p = Neo4jConnection()
    p.remove_node(uid)
    return ({'romve': {"node": uid}}, 200, get_basic_headers())

@app.route('/post/remove/path/<uid>', methods=['post'])
def event_service_remove_path(uid):
    p = Neo4jConnection()
    p.remove_path(uid)
    return ({'romve': {"path": uid}}, 200, get_basic_headers())

@app.route('/xmpp/room/add/<pseudo>/<room>', methods=['post'])
def event_xmpp_room_add_user(pseudo, room):

    room_jid = f"{room}@conference.ifrit.fr"
    member_jid = f"{pseudo}@ifrit.fr"

    result = {}

    def task():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        xmpp = RoomManager(room_jid, member_jid)
        loop.run_until_complete(xmpp.connect())
        asyncio.get_event_loop().run_until_complete(xmpp.disconnected)
        result['success'] = xmpp.success

    thread = threading.Thread(target=task)
    thread.start()
    thread.join()

    if result.get('success'):
       return ({'status': "ok"}, 200, get_basic_headers())
    return ({'status': 'error'}, 500, get_basic_headers())


@app.route('/message/last/<user_id>/<jid>', methods=['get'])
def event_get_user_last_jid_message(user_id, jid):
    p = PostgresConnection()

    try:
        date = p.get_last_jid_message_date(user_id, jid)
        date = date.isoformat()
        return ({'date': date}, 200, get_basic_headers())
    except Exception as ex:
        print(ex)
        p.close()
        return ({'error': str(ex)}, 500, get_basic_headers())




@app.route('/message/last/<user_id>', methods=['get'])
def event_get_all_user_last_jid_message(user_id):
    p = PostgresConnection()
    all = p.get_all_last_jid_message_date(user_id)

    p.close()
    return ({'all': all}, 200, get_basic_headers())



@app.route('/message/last/<user_id>/<jid>/<date>', methods=['post'])
def event_update_user_last_jid_message(user_id, jid, date):
    p = PostgresConnection()
    date = p.update_last_jid_message_date(user_id, jid, date)
    try:
        date = date.isoformat()
    except:
        None

    p.close()
    return ({'date': date}, 200, get_basic_headers())




@app.route('/put/roads', methods=['put'])
def event_service_add_roads():
    if request.json is None:
        return ({'error': "data json"}, 500, get_basic_headers())

    roads = {}
    if "roads" in request.json:
        roads = request.json["roads"]

    p = Neo4jConnection()
    u = p.add_roads(roads)

    return ({'roads': u}, 200, get_basic_headers())

@app.route('/user/caravanserail/source/<id>', methods=['post'])
def event_user_source_caravanserail(id):
    p = PostgresConnection()
    uid_source = p.get_user_caravanserail(id)
    return ({'uid': uid_source}, 200, get_basic_headers())


@app.route('/user/caravanserail/buy/<user_id>/<caravanserail_id>/<item_id>', methods=['post'])
def event_user_buy_caravanserail_item(user_id, caravanserail_id, item_id):
    login = request.headers.get('UserEmail')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    password = request.headers.get('UserPass')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    p = PostgresConnection()
    if  p.check_credential(login, password) == None:
        p.close()
        return ({'error': "credential"}, 403, get_basic_headers())

    uid_source = p.get_user_caravanserail(user_id)
    if uid_source == caravanserail_id:
        (dinar, items) = p.buy_user_caravanserail_item(user_id, caravanserail_id, item_id)
        return ({'dinar': dinar, "items": items}, 200, get_basic_headers())
    else:
        p.close()
        return ({'error': "not permit"}, 403, get_basic_headers())

@app.route('/user/caravanserail/sell/<user_id>/<caravanserail_id>/<item_id>', methods=['post'])
def event_user_sell_caravanserail_item(user_id, caravanserail_id, item_id):
    login = request.headers.get('UserEmail')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    password = request.headers.get('UserPass')
    if login == None:
        return ({'error': "credential"}, 500, get_basic_headers())

    p = PostgresConnection()
    if  p.check_credential(login, password) == None:
        p.close()
        return ({'error': "credential"}, 403, get_basic_headers())

    uid_source = p.get_user_caravanserail(user_id)
    if uid_source == caravanserail_id:
        (dinar, items) = p.sell_user_caravanserail_item(user_id, caravanserail_id, item_id)
        return ({'dinar': dinar, "items": items}, 200, get_basic_headers())
    else:
        p.close()
        return ({'error': "not permit"}, 403, get_basic_headers())

@app.route('/caravanserails/mesh3d/parameters/<id>', methods=['post'])
def event_caravanserails_list(id):
    p = PostgresConnection()
    uid_source = p.get_user_caravanserail(id)

    n = Neo4jConnection()
    ret = n.get_caravanserails_list(uid_source)
    uids = []
    if uid_source != None:
        uids = [f"'{uid_source}'"]

    users_caravanserails = {
        uid_source: p.get_users_in_caravanserail(uid_source)
    }

    for s  in ret:
        users_caravanserails[s['uid']] = p.get_users_in_caravanserail(s['uid'])
        uids.append(f"'{s['uid']}'")
    objects = p.get_worlds_objects(uids)
    for o in objects:
        if users_caravanserails.get(o["uid"]):
            o["users"] = users_caravanserails[o["uid"]]
        else:
            o["users"] =  p.get_users_in_caravanserail(o['uid'])
    p.close()
    return ({'caravanserails': objects}, 200, get_basic_headers())


    return ({'caravanserails': caravanserails}, 200, get_basic_headers())

@app.route('/caravanserails/presence/<uid>', methods=['post'])
def event_caravanserails_presences(uid):

    p = PostgresConnection()
    presences = p.get_users_in_caravanserail(uid)

    p.close()
    return ({'presences': presences}, 200, get_basic_headers())


@app.route('/update/mesh3d/parameters/<id>', methods=['post'])
def event_service_update_mesh3D_parameters(id):
    if request.json is None:
        return ({'error': "data json"}, 500, get_basic_headers())

    parameters = {}
    if "parameters" in request.json:
        parameters = request.json["parameters"]

    p = PostgresConnection()
    p.update_object_paramters(id, parameters)
    p.close()
    return ({'update': id}, 200, get_basic_headers())




@app.route('/get/paths', methods=['GET'])
def event_service_get_roads():
    p = Neo4jConnection()
    u = p.get_paths()
    return (u, 200, get_basic_headers())

@app.route('/get/listing3D', methods=['GET'])
def event_service_get_listing3D():
    p = PostgresConnection()
    u = p.get_meshs()
    p.close()
    return (u, 200, get_basic_headers())


@app.route('/get/3d/word', methods=['GET'])
def event_service_get_word():
    p = PostgresConnection()
    u = p.get_worlds()
    p.close()
    return (u, 200, get_basic_headers())



@app.route('/object3D/link/<uid>/<point>', methods=['POST'])
def event_object3D_link_path(uid, point):
    if request.json is None:
        return ({'error': "data json"}, 500, get_basic_headers())
    path = {}
    if "path" in request.json:
        path = request.json["path"]

    n = Neo4jConnection()
    n.link_object3D(uid, point, path)

    return ({"link": "ok", "uid": uid}, 200, get_basic_headers())

@app.route('/add/3d/word', methods=['PUT'])
def event_service_add_object_world():
    if request.json is None:
        return ({'error': "data json"}, 500, get_basic_headers())

    parameters = {}
    if "parameters" in request.json:
        parameters = request.json["parameters"]

    mesh3D_id = {}
    if "mesh3D_id" in request.json:
        mesh3D_id = request.json["mesh3D_id"]
    else:
        return ({'error': "mesh3D_id"}, 500, get_basic_headers())

    lngLat = {}
    if "lngLat" in request.json:
        lnglat = request.json["lngLat"]
    else:
        return ({'error': "lnglat"}, 500, get_basic_headers())

    p = PostgresConnection()
    n = Neo4jConnection()
    if "uid" in request.json:
        p.update_object3D(uid=request.json["uid"], position=lnglat, parameters=parameters)
        n.update_object3D(uid=request.json["uid"], position=lnglat)
        p.close()
        return ({"uid": request.json["uid"]}, 200, get_basic_headers())
    else:
        uid = p.add_object3D(mesh3D_id=mesh3D_id, position=lnglat,parameters=parameters )
        n.add_object3D(uid=uid, mesh3D_id=mesh3D_id, position=lnglat)
        p.close()
        return ({"uid": uid}, 200, get_basic_headers())

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return (send_from_directory(app.static_folder, path), 200, get_basic_headers())
    else:
        if path != "" and os.path.exists(path):
            return send_from_directory("", path)
        return send_from_directory(app.static_folder, 'index.html')


def get_basic_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Authorization,Content-Type,Accept",
        "Access-Control-Max-Age": "3600",
        "Access-Control-Allow-Credentials": "true"
    }





if __name__ == "__main__":
    # fnam = "./cache/prompt_by_types.json.last.nader"
    # with open(fnam) as f:
    #    j = json.load(f)
    #    print(j["ville"]["thematiques"]["value"])

    port = os.environ['PORT'] if os.environ.get('PORT') is not None else 5418
    socketio.run(app, allow_unsafe_werkzeug=True, host="0.0.0.0", debug=True, port=int(os.environ.get("PORT", port)),
                 use_reloader=False)
