from django.db import models

class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True 

class Cliente(BaseModel):
    name = models.CharField(max_length=512, unique=True)
    email = models.EmailField(max_length=254, unique=True)
    phone = models.CharField(max_length=20, default='', unique=True)
    address = models.TextField(default='')
    ativo  = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Site(BaseModel):
    cliente = models.ForeignKey(Cliente, related_name='sites', on_delete=models.CASCADE)
    name = models.CharField(max_length=512, unique=True)
    url = models.CharField(max_length=512, default='', unique=True)
    description = models.TextField(default='')
    port = models.IntegerField(default=0, unique=True)
    status  = models.BooleanField(default=True)

    def fqdn(self):
        return self.url.replace('http://', '').replace('https://', '').replace('/', '')

    def __str__(self):
        return self.name

