import asyncio
import json
from urllib.parse import urlsplit

from asgiref.sync import sync_to_async
from django.db import close_old_connections
from django.db.models import Count, Max
from django.http.request import validate_host
from django.conf import settings
from rest_framework.authtoken.models import Token

from api.models import Message


@sync_to_async
def unread_state(token):
    close_old_connections()
    try:
        user_id = Token.objects.filter(key=token, user__is_active=True).values_list('user_id', flat=True).first()
        if user_id is None:
            return None
        return Message.objects.filter(sendTo_id=user_id, userId_id__gt=0, status=False).aggregate(
            count=Count('pk'), latestId=Max('pk'),
        )
    finally:
        close_old_connections()


async def notification_socket(scope, receive, send):
    headers = dict(scope.get('headers', []))
    origin = urlsplit(headers.get(b'origin', b'').decode('latin1'))
    host = headers.get(b'host', b'').decode('latin1').lower()
    event = await receive()
    if event['type'] != 'websocket.connect':
        return
    if (scope['path'] not in ('/ws/notifications/', '/api-backend/ws/notifications/')
            or origin.scheme not in ('http', 'https') or origin.netloc.lower() != host
            or not validate_host(origin.hostname or '', settings.ALLOWED_HOSTS)):
        await send({'type': 'websocket.close', 'code': 4403})
        return

    await send({'type': 'websocket.accept'})
    try:
        event = await asyncio.wait_for(receive(), timeout=5)
    except asyncio.TimeoutError:
        await send({'type': 'websocket.close', 'code': 4401})
        return
    if event['type'] == 'websocket.disconnect':
        return
    token = event.get('text') or ''
    if len(token) != 40:
        await send({'type': 'websocket.close', 'code': 4401})
        return

    previous = None
    while True:
        state = await unread_state(token)
        if state is None:
            await send({'type': 'websocket.close', 'code': 4401})
            return
        if state != previous:
            await send({'type': 'websocket.send', 'text': json.dumps(state)})
            previous = state
        else:
            # Keep reverse proxies from timing out an idle notification socket.
            await send({'type': 'websocket.send', 'text': '{"type":"heartbeat"}'})
        try:
            event = await asyncio.wait_for(receive(), timeout=10)
        except asyncio.TimeoutError:
            continue
        if event['type'] == 'websocket.disconnect':
            return
        await send({'type': 'websocket.close', 'code': 1008})
        return
