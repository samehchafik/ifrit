import asyncio
from slixmpp import ClientXMPP

ADMIN_NICKNAME = "admin"
ADMIN_JID = f"{ADMIN_NICKNAME}@ifrit.fr"
ADMIN_PASSWORD = "Admin2IFrit'S"  # 🔐

class RoomManager(ClientXMPP):
    def __init__(self, room_jid, member_jid, admin_jid=ADMIN_JID, admin_password=ADMIN_PASSWORD, nickname="admin"):
        super().__init__(admin_jid, admin_password)

        self.room_jid = room_jid
        self.member_jid = member_jid
        self.nickname = nickname
        self.success = False

        self.add_event_handler("session_start", self.session_start)
        self.add_event_handler("failed_auth", self.failed_auth)

        self.register_plugin("xep_0030")  # Service discovery
        self.register_plugin("xep_0045")  # Multi-user chat

    async def session_start(self, _):
        try:
            self.send_presence()
            #await self.get_roster()
            await self.plugin["xep_0045"].join_muc(self.room_jid, self.nickname)

            print(f"✅ Rejoint la room {self.room_jid}")
            await self.plugin["xep_0045"].set_affiliation(
                self.room_jid, jid=self.member_jid, affiliation="member"
            )

            print(f"✅ {self.member_jid} ajouté comme membre")

            self.success = True
        except Exception as e:
            print("❌ Erreur :", e)
        finally:
            self.disconnect()

    def failed_auth(self, _):
        print("❌ Auth échouée")
        self.success = False
        self.disconnect()

    async def run(self):
        await self.connect()
        asyncio.get_event_loop().run_until_complete(self.disconnected)
        #await self.wait_until_disconnected()
        return self.success


class RoomPresenceChecker(ClientXMPP):
    def __init__(self, room_jid, admin_jid=ADMIN_JID, admin_password=ADMIN_PASSWORD):
        super().__init__(admin_jid, admin_password)
        self.room_jid = room_jid
        self.occupants = []

        self.add_event_handler("session_start", self.session_start)
        self.register_plugin('xep_0030')  # Service Discovery
        self.register_plugin('xep_0045')  # MUC

    async def session_start(self, event):
        self.send_presence()

        try:
            info = await self.plugin['xep_0030'].get_items(jid=self.room_jid)
            print(info)
            self.occupants = [item[0] for item in info['disco_items']]
            print(f"Occupants in {self.room_jid}: {self.occupants}")
        except Exception as e:
            print("Erreur:", e)
        finally:
            self.disconnect()


















