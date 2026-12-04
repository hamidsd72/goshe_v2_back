from django.core.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import RedirectRoute, normalize_redirect_path


class RedirectRouteLookup(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)

    def get(self, request):
        try:
            source = normalize_redirect_path(request.query_params.get('path', ''))
        except ValidationError:
            destination = None
        else:
            rule = RedirectRoute.objects.filter(source_path=source).first()
            # Database collations may compare distinct browser paths as equal.
            destination = rule.destination_path if rule and rule.source_path == source else None
        return Response({'destination': destination}, headers={'Cache-Control': 'no-store'})
