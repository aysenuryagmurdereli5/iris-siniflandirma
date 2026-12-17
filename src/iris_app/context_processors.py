"""Tüm şablonlara otomatik eklenen değişkenler."""
from .views import is_writer


def roles(request):
    """Şablonlarda {% if is_writer %} yazabilmek için.

    Writer grubundaki kullanıcılar ve superuser için True döner. Eskiden şablonlarda
    `user.groups.all.0.name == 'Writer'` yazılıyordu; kullanıcı birden fazla grupta olursa
    yanlış çalışırdı. Tek bir yerde (views.is_writer) tanımlamak hem daha güvenli hem daha temiz.
    """
    return {"is_writer": is_writer(request.user)}
