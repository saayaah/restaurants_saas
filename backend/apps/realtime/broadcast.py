from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def kitchen_group(restaurant_id):
    return f"kitchen_{restaurant_id}"


def session_group(session_id):
    return f"session_{session_id}"


def publish(group, payload):
    """Send an event to everyone in a group. Called only after the database change is committed."""
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(group, {"type": "order.event", "payload": payload})
