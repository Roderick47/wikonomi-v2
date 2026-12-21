from uuid import uuid4

from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "description", "category", "image")
        widgets = {
            "name": forms.TextInput(attrs={"data-suggest": "product", "placeholder": "Include brand and pack size"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"]
        if Product.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This product already exists. Select it when reporting a price.")
        return name

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and "image" in self.changed_data and image.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Choose an image up to 10 MB.")
        return image


@login_required
def product_form(request, pk=None):
    item = get_object_or_404(Product, pk=pk) if pk else Product(created_by=request.user)
    if pk and not (request.user.is_staff or request.user.pk == item.created_by_id):
        raise PermissionDenied
    form = ProductForm(request.POST if request.method == "POST" else None, request.FILES, instance=item)
    if request.method == "POST" and form.is_valid():
        if not pk:
            item.slug = (slugify(item.name)[:39] or "product") + "-" + uuid4().hex[:10]
        form.save()
        return redirect("product_detail", pk=item.pk)
    return render(request, "product_form.html", {"form": form, "editing": bool(pk)})
