from django.db import models

class Device(models.Model):
    name= models.Charfield(max_length=100)
    location = models.CharField(max_length=200)

