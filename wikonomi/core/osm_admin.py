from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.utils.html import format_html

from .management.commands.sync_png import parse_ref
from .models import OSMPlace, OSMSync
from .osm_source import TYPES
from .osm_sync import publish


class SyncForm(forms.ModelForm):
    class Meta:
        model = OSMSync
        fields = ['task','reference']

    def clean_reference(self):
        if self.cleaned_data.get('task')=='single':
            try:
                return parse_ref(self.cleaned_data['reference'])
            except ValueError as exc:
                raise forms.ValidationError(str(exc))
        return ''


@admin.register(OSMSync)
class SyncAdmin(admin.ModelAdmin):
    form = SyncForm
    list_display = ('id','task','reference','status','created','finished','result')
    list_filter = ('task','status')
    ordering = ('-id',)

    def has_change_permission(self,request,obj=None):
        return False

    def has_add_permission(self,request):
        return request.user.is_superuser

    def has_delete_permission(self,request,obj=None):
        return False

    def get_readonly_fields(self,request,obj=None):
        return ['task','reference','status','started','finished','result'] if obj else []


@admin.register(OSMPlace)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ('name','source','kind','status','reason','changed')
    list_filter = ('status','kind')
    search_fields = ('name','key','reason')
    readonly_fields = ('source','key','name','kind','status','reason','published','proposed','branch','changed')
    actions = ('approve','dismiss')

    def source(self,obj):
        ref = obj.key.split(':')[1]
        return format_html('<a href="https://www.openstreetmap.org/{}/{}">{}</a>',TYPES[ref[0]],ref[1:],ref)

    def has_add_permission(self,request):
        return False

    def has_delete_permission(self,request,obj=None):
        return False

    def has_change_permission(self,request,obj=None):
        return request.user.is_superuser

    @admin.action(description='Approve proposed imports or changes', permissions=['change'])
    def approve(self,request,queryset):
        count = 0
        for pk in queryset.values_list('pk',flat=True):
            with transaction.atomic():
                place = OSMPlace.objects.select_for_update().get(pk=pk)
                if place.status!='review' or not place.proposed:
                    continue
                try:
                    publish(place,place.proposed)
                except ValueError as e:
                    self.message_user(request,str(e),messages.WARNING)
                    continue
                place.save()
                count+=1
        self.message_user(request,f'Published {count} places')

    @admin.action(description='Dismiss and protect from automated changes', permissions=['change'])
    def dismiss(self,request,queryset):
        queryset.filter(status='review').update(status='ignored')
