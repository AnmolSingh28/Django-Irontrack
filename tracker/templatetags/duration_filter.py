from django import template

register = template.Library()

@register.filter
def seconds_to_hms(value):
    try:
        value = int(value)
        hours = value // 3600
        minutes = (value % 3600) // 60
        seconds = value % 60
        return f"{hours:02}:{minutes:02}:{seconds:02}"
    except:
        return "00:00:00"
