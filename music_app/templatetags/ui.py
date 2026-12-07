from django import template

register = template.Library()


@register.filter
def field(bound_field):
    """Render a form field with the app's input styling."""
    widget = bound_field.field.widget
    if widget.input_type in ("checkbox", "radio") if hasattr(widget, "input_type") else False:
        return bound_field
    if widget.__class__.__name__ in ("CheckboxSelectMultiple", "RadioSelect"):
        return bound_field.as_widget(attrs={"class": "space-y-2 text-sm"})
    attrs = {"class": "field"}
    if widget.__class__.__name__ == "Textarea":
        attrs["rows"] = 3
    return bound_field.as_widget(attrs=attrs)
