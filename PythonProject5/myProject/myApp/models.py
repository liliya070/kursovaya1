from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Client(models.Model):

    full_name = models.CharField(max_length=255, verbose_name='ФИО')
    email = models.EmailField(max_length=255, blank=True, verbose_name='Email')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Телефон')
    registration_date = models.DateField(verbose_name='Дата регистрации')
    created_date = models.DateField(auto_now_add=True, verbose_name='Дата создания')



class Producer(models.Model):
    full_name = models.CharField(max_length=255, verbose_name='ФИО')
    specialization = models.CharField(max_length=100, blank=True, verbose_name='Специализация')
    experience_years = models.IntegerField(default=0, verbose_name='Опыт (лет)')
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Почасовая ставка')


class Session(models.Model):
    STATUS_CHOICES = [
        ('Запланирована', 'Запланирована'),
        ('В процессе', 'В процессе'),
        ('Завершена', 'Завершена'),
        ('Отменена', 'Отменена'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='sessions', verbose_name='Клиент')
    producer = models.ForeignKey(Producer, on_delete=models.CASCADE, related_name='sessions', verbose_name='Продюсер')
    session_date = models.DateField(verbose_name='Дата сессии')
    duration_hours = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='Длительность (часы)')
    studio_room = models.CharField(max_length=50, verbose_name='Студия')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, verbose_name='Статус')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создана')




class Track(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='tracks', verbose_name='Сессия')
    title = models.CharField(max_length=255, verbose_name='Название')
    genre = models.CharField(max_length=100, blank=True, verbose_name='Жанр')
    recording_date = models.DateField(verbose_name='Дата записи')
    file_path = models.CharField(max_length=255, blank=True, verbose_name='Путь к файлу')
    duration_minutes = models.IntegerField(verbose_name='Длительность (минуты)')



class Payment(models.Model):
    STATUS_CHOICES = [
        ('Ожидает оплаты', 'Ожидает оплаты'),
        ('Оплачено', 'Оплачено'),
        ('Отменено', 'Отменено'),
    ]
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='payments', verbose_name='Сессия')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='payments', verbose_name='Клиент')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Сумма')
    payment_date = models.DateField(verbose_name='Дата платежа')
    payment_method = models.CharField(max_length=50, verbose_name='Метод оплаты')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, verbose_name='Статус')



class Copyright(models.Model):

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name='copyrights', verbose_name='Трек')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='copyrights', verbose_name='Клиент')
    registration_number = models.CharField(max_length=100, unique=True, verbose_name='Номер регистрации')
    registration_date = models.DateField(verbose_name='Дата регистрации')
    date = models.DateField(verbose_name='Дата')
    expiration_date = models.DateField(verbose_name='Дата истечения')
    status = models.CharField(max_length=50, verbose_name='Статус')



