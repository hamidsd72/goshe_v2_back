from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from rest_framework.authtoken.admin import TokenAdmin
from rest_framework.authtoken.models import TokenProxy

from .models import User 
from .services import normalize_iran_mobile

UserAdmin.fieldsets += (
    ("فیلدها", {'fields': ('is_author','special_user','amount','link','avatar','timer','code','codeMelly','province','city','address')}),
)
 
admin.site.register(User, UserAdmin)


class PhoneSearchTokenAdmin(TokenAdmin):
    search_fields = ('user__username',)

    def get_search_results(self, request, queryset, search_term):
        search_term = search_term.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789'))
        try:
            mobile = normalize_iran_mobile(search_term)
        except ValueError:
            return super().get_search_results(request, queryset, search_term)
        return queryset.filter(user__username__in=(mobile, mobile[1:])), False


admin.site.unregister(TokenProxy)
admin.site.register(TokenProxy, PhoneSearchTokenAdmin)
