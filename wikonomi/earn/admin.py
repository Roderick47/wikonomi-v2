from django.contrib import admin
from .models import Stewardship
from .services import progress, review


@admin.register(Stewardship)
class StewardAdmin(admin.ModelAdmin):
    list_display = ("store", "member", "state", "due", "reviewer")
    list_filter = ("state",)
    readonly_fields = ("store", "member", "state", "started", "due", "reviewer", "reviewed_at",
                       "evidence", "photo_reports")
    actions = ("approve", "release")

    def photo_reports(self, obj):
        return progress(obj)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def apply(self, request, queryset, approve):
        count = sum(review(pk, request.user, approve) for pk in queryset.values_list("pk", flat=True))
        self.message_user(request, f"{count} records changed.")

    @admin.action(permissions=["change"], description="Approve after checking reports and marketing evidence")
    def approve(self, request, queryset):
        self.apply(request, queryset, True)

    @admin.action(permissions=["change"], description="Release selected reservations or stewardship")
    def release(self, request, queryset):
        self.apply(request, queryset, False)
