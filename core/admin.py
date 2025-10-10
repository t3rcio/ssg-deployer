from django.contrib import admin
from .models import Cliente, Site


class SiteInline(admin.TabularInline):
	model = Site
	extra = 0
	fields = ('name', 'url', 'port', 'status')
	readonly_fields = ()


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
	list_display = ('name', 'email', 'phone', 'ativo', 'created_at')
	search_fields = ('name', 'email', 'phone')
	list_filter = ('ativo',)
	inlines = (SiteInline,)
	ordering = ('name',)


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
	list_display = ('name', 'cliente', 'url', 'port', 'status', 'created_at')
	search_fields = ('name', 'url', 'cliente__name')
	list_filter = ('status', 'cliente')
	raw_id_fields = ('cliente',)
	ordering = ('cliente', 'name')

