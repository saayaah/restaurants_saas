from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from http.cookies import SimpleCookie

from apps.dining.auth import cookie_name, hash_token
from apps.dining.models import DiningSession
from apps.tables.services import resolve_token

from .auth import staff_from_token
from .broadcast import kitchen_group, session_group


class KitchenConsumer(AsyncJsonWebsocketConsumer):
    """Kitchen and owner live queue. Authenticates with the first message, never with a token in the URL."""

    async def connect(self):
        self.group = None
        await self.accept()

    async def receive_json(self, content, **kwargs):
        if self.group is not None:
            return  # clients only receive; commands go through REST (D-024)
        if content.get("type") != "auth":
            await self.close(code=4401)
            return
        user, membership = await database_sync_to_async(staff_from_token)(content.get("token", ""))
        if membership is None:
            await self.close(code=4403)
            return
        self.group = kitchen_group(membership.restaurant_id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.send_json({"type": "ready", "role": membership.role})

    async def disconnect(self, code):
        if self.group is not None:
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def order_event(self, event):
        await self.send_json(event["payload"])


class SessionConsumer(AsyncJsonWebsocketConsumer):
    """A guest's own session. The guest's cookie identifies the session; nothing else is accepted."""

    async def connect(self):
        token = self.scope["url_route"]["kwargs"]["token"]
        session_id = await database_sync_to_async(self._session_for)(token)
        if session_id is None:
            await self.close(code=4401)
            return
        self.group = session_group(session_id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    def _session_for(self, token):
        qr = resolve_token(token)
        if qr is None:
            return None
        restaurant = qr.restaurant
        cookies = SimpleCookie()
        for name, value in self.scope.get("headers", []):
            if name == b"cookie":
                cookies.load(value.decode())
        raw = cookies[cookie_name(restaurant)].value if cookie_name(restaurant) in cookies else ""
        if not raw:
            return None
        session = DiningSession.objects.filter(
            restaurant=restaurant, session_token_hash=hash_token(raw), status=DiningSession.Status.ACTIVE
        ).first()
        return session.id if session else None

    async def disconnect(self, code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def order_event(self, event):
        await self.send_json(event["payload"])
