from django.contrib import admin
from .models import (
    BulkImportImage,
    BulkImportRow,
    BulkImportSession,
    Business,
    BusinessAlias,
    BusinessBranch,
    BusinessInventoryItem,
    Category,
    PriceReport,
    Product,
    ProductAlias,
    ProductImage,
)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'created_by', 'ai_assisted', 'created_via', 'created_at', 'alias_count')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'tags__name')
    list_filter = ('category', 'ai_assisted', 'created_via', 'created_at')
    readonly_fields = ('created_at',)
    
    def alias_count(self, obj):
        return obj.aliases.count()
    alias_count.short_description = 'Aliases'

class ProductAliasInline(admin.TabularInline):
    model = ProductAlias
    extra = 1
    readonly_fields = ('normalized_name', 'created_at')

@admin.register(ProductAlias)
class ProductAliasAdmin(admin.ModelAdmin):
    list_display = ('alias_name', 'canonical_product', 'normalized_name', 'is_active', 'created_by', 'created_at')
    list_filter = ('is_active', 'created_at', 'canonical_product')
    search_fields = ('alias_name', 'canonical_product__name', 'normalized_name')
    readonly_fields = ('normalized_name', 'created_at')
    list_editable = ('is_active',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('canonical_product', 'created_by')

class BusinessAliasInline(admin.TabularInline):
    model = BusinessAlias
    extra = 1
    readonly_fields = ('normalized_name', 'created_at')

class BusinessBranchInline(admin.TabularInline):
    model = BusinessBranch
    extra = 1
    readonly_fields = ('created_at',)
    fields = ('name', 'slug', 'address', 'latitude', 'longitude', 'phone', 'email', 'is_main_branch', 'is_active')

@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'alias_count', 'branch_count')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)
    readonly_fields = ('created_at',)
    inlines = [BusinessAliasInline, BusinessBranchInline]
    
    def alias_count(self, obj):
        return obj.aliases.count()
    alias_count.short_description = 'Aliases'
    
    def branch_count(self, obj):
        return obj.branches.count()
    branch_count.short_description = 'Branches'
    
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('aliases', 'branches')

@admin.register(BusinessAlias)
class BusinessAliasAdmin(admin.ModelAdmin):
    list_display = ('alias_name', 'canonical_business', 'normalized_name', 'is_active', 'created_by', 'created_at')
    list_filter = ('is_active', 'created_at', 'canonical_business')
    search_fields = ('alias_name', 'canonical_business__name', 'normalized_name')
    readonly_fields = ('normalized_name', 'created_at')
    list_editable = ('is_active',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('canonical_business', 'created_by')

@admin.register(BusinessBranch)
class BusinessBranchAdmin(admin.ModelAdmin):
    list_display = ('canonical_business', 'name', 'address', 'is_main_branch', 'is_active', 'created_at')
    list_filter = ('is_active', 'is_main_branch', 'created_at', 'canonical_business')
    search_fields = ('name', 'canonical_business__name', 'address')
    readonly_fields = ('created_at',)
    list_editable = ('is_active',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('canonical_business')

@admin.register(PriceReport)
class PriceReportAdmin(admin.ModelAdmin):
    list_display = ('product', 'price', 'currency', 'business', 'user', 'ai_assisted', 'created_via', 'observed_at')
    list_filter = ('currency', 'ai_assisted', 'created_via', 'observed_at', 'product__category', 'business')
    search_fields = ('product__name', 'user__username', 'notes', 'business__name')
    readonly_fields = ('observed_at', 'updated_at', 'h3_res9', 'h3_res8')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'business', 'original_filename', 'is_primary', 'sort_order', 'created_at')
    list_filter = ('is_primary', 'business', 'created_at')
    search_fields = ('product__name', 'business__name', 'original_filename', 'content_hash')
    readonly_fields = ('created_at', 'content_hash')


@admin.register(BusinessInventoryItem)
class BusinessInventoryItemAdmin(admin.ModelAdmin):
    list_display = ('business', 'product', 'sku', 'barcode', 'stock_quantity', 'updated_at')
    list_filter = ('business', 'updated_at')
    search_fields = ('business__name', 'product__name', 'sku', 'barcode', 'brand')
    readonly_fields = ('created_at', 'updated_at')


class BulkImportRowInline(admin.TabularInline):
    model = BulkImportRow
    extra = 0
    fields = ('row_number', 'product_name', 'sku', 'barcode', 'status', 'product')
    readonly_fields = fields
    can_delete = False
    show_change_link = True


@admin.register(BulkImportSession)
class BulkImportSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'business', 'user', 'status', 'valid_rows', 'total_images', 'progress_percent', 'created_at')
    list_filter = ('status', 'business', 'created_at')
    search_fields = ('id', 'business__name', 'user__username', 'inventory_filename')
    readonly_fields = ('id', 'created_at', 'updated_at', 'started_at', 'completed_at')


@admin.register(BulkImportRow)
class BulkImportRowAdmin(admin.ModelAdmin):
    list_display = ('session', 'row_number', 'product_name', 'sku', 'barcode', 'status')
    list_filter = ('status',)
    search_fields = ('product_name', 'sku', 'barcode', 'session__business__name')
    readonly_fields = ('imported_at',)


@admin.register(BulkImportImage)
class BulkImportImageAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'session', 'status', 'match_method', 'confidence', 'is_primary')
    list_filter = ('status', 'match_method', 'is_primary')
    search_fields = ('original_filename', 'content_hash', 'session__business__name')
    readonly_fields = ('uploaded_at', 'imported_at', 'content_hash')

from . import osm_admin  # noqa: F401, E402
