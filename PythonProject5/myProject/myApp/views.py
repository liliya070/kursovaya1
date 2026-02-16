from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count, Sum
from datetime import date, timedelta, timezone
from .models import *
from django.db import connection

class CustomLoginView(LoginView):
    template_name = 'login/login.html'
    redirect_authenticated_user = True


def is_admin(user):
    return user.is_superuser or user.is_staff


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('home')
        else:

            return render(request, 'login.html', {'error': 'Неверное имя пользователя или пароль'})

    return render(request, 'login.html')


def logout_view(request):

    logout(request)
    messages.info(request, 'Вы успешно вышли из системы.')
    return redirect('login')




@login_required
def home(request):

    total_clients = Client.objects.count()
    total_producers = Producer.objects.count()
    total_sessions = Session.objects.count()
    total_tracks = Track.objects.count()
    total_payments = Payment.objects.count()


    total_revenue = Payment.objects.filter(status='Оплачено').aggregate(
        total=Sum('amount')
    )['total'] or 0

    pending_payments = Payment.objects.filter(status='Ожидает оплаты').aggregate(
        total=Sum('amount')
    )['total'] or 0


    today_sessions = Session.objects.filter(session_date=date.today())


    recent_sessions = Session.objects.select_related('client', 'producer').order_by('-session_date')[:5]


    session_status_stats = Session.objects.values('status').annotate(count=Count('id'))

    context = {
        'total_clients': total_clients,
        'total_producers': total_producers,
        'total_sessions': total_sessions,
        'total_tracks': total_tracks,
        'total_payments': total_payments,
        'total_revenue': total_revenue,
        'pending_payments': pending_payments,
        'today_sessions': today_sessions,
        'recent_sessions': recent_sessions,
        'session_status_stats': session_status_stats,
    }

    return render(request, 'home.html', context)




@login_required
def client_list(request):

    clients = Client.objects.all()


    query = request.GET.get('q', '')
    if query:
        clients = clients.filter(
            Q(full_name__icontains=query) |
            Q(email__icontains=query) |
            Q(phone__icontains=query)
        )


    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date:
        clients = clients.filter(registration_date__gte=start_date)
    if end_date:
        clients = clients.filter(registration_date__lte=end_date)


    sort_by = request.GET.get('sort', '-registration_date')
    clients = clients.order_by(sort_by)

    context = {
        'clients': clients,
        'query': query,
        'start_date': start_date,
        'end_date': end_date,
        'sort_by': sort_by,
    }

    return render(request, 'clients/list.html', context)


@login_required
def client_create(request):

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        registration_date = request.POST.get('registration_date', '')

        if full_name and registration_date:
            try:
                client = Client.objects.create(
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    registration_date=registration_date
                )
                messages.success(request, f'Клиент "{full_name}" успешно добавлен!')
                return redirect('client_list')
            except Exception as e:
                messages.error(request, f'Ошибка при добавлении клиента: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'clients/form.html', {'action': 'create'})


@login_required
def client_edit(request, pk):

    client = get_object_or_404(Client, pk=pk)

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        registration_date = request.POST.get('registration_date', '')

        if full_name and registration_date:
            try:
                client.full_name = full_name
                client.email = email
                client.phone = phone
                client.registration_date = registration_date
                client.save()
                messages.success(request, f'Клиент "{full_name}" успешно обновлен!')
                return redirect('client_list')
            except Exception as e:
                messages.error(request, f'Ошибка при обновлении клиента: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'clients/form.html', {'client': client, 'action': 'edit'})


@login_required
def client_delete(request, pk):

    client = get_object_or_404(Client, pk=pk)

    if request.method == 'POST':
        client_name = client.full_name
        client.delete()
        messages.success(request, f'Клиент "{client_name}" успешно удален!')
        return redirect('client_list')

    return render(request, 'clients/confirm_delete.html', {'client': client})



@login_required
def producer_list(request):

    producers = Producer.objects.all()


    query = request.GET.get('q', '')
    if query:
        producers = producers.filter(
            Q(full_name__icontains=query) |
            Q(specialization__icontains=query)
        )


    min_experience = request.GET.get('min_experience')
    if min_experience and min_experience.isdigit():
        producers = producers.filter(experience_years__gte=int(min_experience))

    context = {
        'producers': producers,
        'query': query,
        'min_experience': min_experience,
    }

    return render(request, 'producers/list.html', context)


@login_required
def producer_create(request):

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        specialization = request.POST.get('specialization', '').strip()
        experience_years = request.POST.get('experience_years', '0')
        hourly_rate = request.POST.get('hourly_rate', '0')

        if full_name:
            try:
                producer = Producer.objects.create(
                    full_name=full_name,
                    specialization=specialization,
                    experience_years=int(experience_years),
                    hourly_rate=float(hourly_rate)
                )
                messages.success(request, f'Продюсер "{full_name}" успешно добавлен!')
                return redirect('producer_list')
            except Exception as e:
                messages.error(request, f'Ошибка при добавлении продюсера: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'producers/form.html', {'action': 'create'})


@login_required
def producer_edit(request, pk):

    producer = get_object_or_404(Producer, pk=pk)

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        specialization = request.POST.get('specialization', '').strip()
        experience_years = request.POST.get('experience_years', '0')
        hourly_rate = request.POST.get('hourly_rate', '0')

        if full_name:
            try:
                producer.full_name = full_name
                producer.specialization = specialization
                producer.experience_years = int(experience_years)
                producer.hourly_rate = float(hourly_rate)
                producer.save()
                messages.success(request, f'Продюсер "{full_name}" успешно обновлен!')
                return redirect('producer_list')
            except Exception as e:
                messages.error(request, f'Ошибка при обновлении продюсера: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'producers/form.html', {'producer': producer, 'action': 'edit'})


@login_required
def producer_delete(request, pk):

    producer = get_object_or_404(Producer, pk=pk)

    if request.method == 'POST':
        producer_name = producer.full_name
        producer.delete()
        messages.success(request, f'Продюсер "{producer_name}" успешно удален!')
        return redirect('producer_list')

    return render(request, 'producers/confirm_delete.html', {'producer': producer})



@login_required
def session_list(request):
    sessions = Session.objects.select_related('client', 'producer').all()


    query = request.GET.get('q', '')
    if query:
        sessions = sessions.filter(
            Q(client__full_name__icontains=query) |
            Q(producer__full_name__icontains=query) |
            Q(studio_room__icontains=query)
        )


    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date:
        sessions = sessions.filter(session_date__gte=start_date)
    if end_date:
        sessions = sessions.filter(session_date__lte=end_date)


    status = request.GET.get('status')
    if status:
        sessions = sessions.filter(status=status)


    sort_by = request.GET.get('sort', '-session_date')
    sessions = sessions.order_by(sort_by)

    context = {
        'sessions': sessions,
        'query': query,
        'start_date': start_date,
        'end_date': end_date,
        'status': status,
        'sort_by': sort_by,
        'status_choices': Session.STATUS_CHOICES,
    }

    return render(request, 'sessions/list.html', context)


@login_required
def session_create(request):
    if request.method == 'POST':

        client_id = request.POST.get('client_id')
        producer_id = request.POST.get('producer_id')
        session_date = request.POST.get('session_date')
        duration_hours = request.POST.get('duration_hours', 0)
        studio_room = request.POST.get('studio_room')
        status = request.POST.get('status')


        client = get_object_or_404(Client, id=client_id)
        producer = get_object_or_404(Producer, id=producer_id)


        Session.objects.create(
            client=client,
            producer=producer,
            session_date=session_date,
            duration_hours=duration_hours,
            studio_room=studio_room,
            status=status
        )

        return redirect('session_list')
    else:

        clients = Client.objects.all()
        producers = Producer.objects.all()

        return render(request, 'sessions/form.html', {
            'action': 'create',
            'clients': clients,
            'producers': producers,
            'status_choices': Session.STATUS_CHOICES,
        })


@login_required
def session_edit(request, pk):

    session = get_object_or_404(Session, pk=pk)
    clients = Client.objects.all()
    producers = Producer.objects.all()

    if request.method == 'POST':
        client_id = request.POST.get('client_id')
        producer_id = request.POST.get('producer_id')
        session_date = request.POST.get('session_date', '').strip()
        duration_hours = request.POST.get('duration_hours', '0').strip()
        studio_room = request.POST.get('studio_room', '').strip()
        status = request.POST.get('status', 'Запланирована').strip()


        if not all([client_id, producer_id, session_date, studio_room]):
            messages.error(request, 'Пожалуйста, заполните все обязательные поля.')
            return render(request, 'sessions/form.html', {
                'session': session,
                'action': 'edit',
                'clients': clients,
                'producers': producers
            })

        try:

            client = get_object_or_404(Client, pk=client_id)
            producer = get_object_or_404(Producer, pk=producer_id)
            duration = float(duration_hours)


            session.client = client
            session.producer = producer
            session.session_date = session_date
            session.duration_hours = duration
            session.studio_room = studio_room
            session.status = status
            session.save()

            messages.success(request, f'Сессия #{session.id} успешно обновлена!')
            return redirect('session_list')

        except Client.DoesNotExist:
            messages.error(request, 'Выбранный клиент не найден.')
        except Producer.DoesNotExist:
            messages.error(request, 'Выбранный продюсер не найден.')
        except ValueError:
            messages.error(request, 'Некорректное значение для длительности.')
        except Exception as e:
            messages.error(request, f'Ошибка при обновлении сессии: {str(e)}')

    return render(request, 'sessions/form.html', {
        'session': session,
        'action': 'edit',
        'clients': clients,
        'producers': producers
    })


@login_required
def session_delete(request, pk):

    session = get_object_or_404(Session, pk=pk)

    if request.method == 'POST':
        session_id = session.id
        session.delete()
        messages.success(request, f'Сессия #{session_id} успешно удалена!')
        return redirect('session_list')

    return render(request, 'sessions/confirm_delete.html', {'session': session})




@login_required
def track_list(request):

    tracks = Track.objects.select_related('session__client').all().order_by('-recording_date')


    query = request.GET.get('q', '')
    genre = request.GET.get('genre', '')
    date_filter = request.GET.get('date_filter', '')


    if query:
        tracks = tracks.filter(
            Q(title__icontains=query) |
            Q(genre__icontains=query) |
            Q(session__client__full_name__icontains=query)
        )


    if genre:
        tracks = tracks.filter(genre__icontains=genre)


    if date_filter:
        try:
            days = int(date_filter)
            date_threshold = timezone.now().date() - timedelta(days=days)
            tracks = tracks.filter(recording_date__gte=date_threshold)
        except (ValueError, TypeError):
            pass

    context = {
        'tracks': tracks,
        'query': query,
        'genre': genre,
        'date_filter': date_filter,
    }

    return render(request, 'tracks/list.html', context)


@login_required
def track_create(request):

    sessions = Session.objects.select_related('client').all()

    if request.method == 'POST':
        session_id = request.POST.get('session_id')
        title = request.POST.get('title', '').strip()
        genre = request.POST.get('genre', '').strip()
        recording_date = request.POST.get('recording_date', '')
        file_path = request.POST.get('file_path', '').strip()
        duration_minutes = request.POST.get('duration_minutes', '0')

        if session_id and title and recording_date:
            try:
                track = Track.objects.create(
                    session_id=session_id,
                    title=title,
                    genre=genre,
                    recording_date=recording_date,
                    file_path=file_path,
                    duration_minutes=int(duration_minutes)
                )
                messages.success(request, f'Трек "{title}" успешно добавлен!')
                return redirect('track_list')
            except Exception as e:
                messages.error(request, f'Ошибка при добавлении трека: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'tracks/form.html', {
        'action': 'create',
        'sessions': sessions
    })


@login_required
def track_edit(request, pk):

    track = get_object_or_404(Track, pk=pk)

    sessions = Session.objects.select_related('client').all()

    if request.method == 'POST':
        session_id = request.POST.get('session_id')
        title = request.POST.get('title', '').strip()
        genre = request.POST.get('genre', '').strip()
        recording_date = request.POST.get('recording_date', '')
        file_path = request.POST.get('file_path', '').strip()
        duration_minutes = request.POST.get('duration_minutes', '0')

        if session_id and title and recording_date:
            try:
                track.session_id = session_id
                track.title = title
                track.genre = genre
                track.recording_date = recording_date
                track.file_path = file_path
                track.duration_minutes = int(duration_minutes)
                track.save()
                messages.success(request, f'Трек "{title}" успешно обновлен!')
                return redirect('track_list')
            except Exception as e:
                messages.error(request, f'Ошибка при обновлении трека: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, заполните обязательные поля.')

    return render(request, 'tracks/form.html', {
        'track': track,
        'action': 'edit',
        'sessions': sessions
    })


@login_required
def track_delete(request, pk):

    track = get_object_or_404(Track, pk=pk)

    if request.method == 'POST':
        track_title = track.title
        track.delete()
        messages.success(request, f'Трек "{track_title}" успешно удален!')
        return redirect('track_list')

    return render(request, 'tracks/confirm_delete.html', {'track': track})




@login_required
def payment_list(request):

    payments = Payment.objects.select_related('session', 'client').all()


    query = request.GET.get('q', '')
    if query:
        payments = payments.filter(
            Q(client__full_name__icontains=query) |
            Q(payment_method__icontains=query)
        )


    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date:
        payments = payments.filter(payment_date__gte=start_date)
    if end_date:
        payments = payments.filter(payment_date__lte=end_date)


    status = request.GET.get('status')
    if status:
        payments = payments.filter(status=status)


    total_amount = payments.aggregate(total=Sum('amount'))['total'] or 0
    paid_amount = payments.filter(status='Оплачено').aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'payments': payments,
        'query': query,
        'start_date': start_date,
        'end_date': end_date,
        'status': status,
        'total_amount': total_amount,
        'paid_amount': paid_amount,
        'status_choices': Payment.STATUS_CHOICES,
    }

    return render(request, 'payments/list.html', context)


@login_required
def payment_create(request):
    if request.method == 'POST':

        session_id = request.POST.get('session_id')
        client_id = request.POST.get('client_id')
        amount = request.POST.get('amount')
        payment_date = request.POST.get('payment_date')
        payment_method = request.POST.get('payment_method')
        status = request.POST.get('status')


        session = get_object_or_404(Session, id=session_id)
        client = get_object_or_404(Client, id=client_id)


        Payment.objects.create(
            session=session,
            client=client,
            amount=amount,
            payment_date=payment_date,
            payment_method=payment_method,
            status=status
        )


        return redirect('payment_list')
    else:

        sessions = Session.objects.all()
        clients = Client.objects.all()


        payment_method_choices = [
            ('Банковская карта', 'Банковская карта'),
            ('Наличные', 'Наличные'),
            ('Безналичный расчет', 'Безналичный расчет'),
        ]


        status_choices = Payment.STATUS_CHOICES

        return render(request, 'payments/form.html', {
            'action': 'create',
            'sessions': sessions,
            'clients': clients,
            'status_choices': status_choices,
            'payment_method_choices': payment_method_choices,  # ← Добавлено
        })

@login_required
def payment_edit(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id)
    if request.method == 'POST':
        payment.session_id = request.POST.get('session_id')
        payment.client_id = request.POST.get('client_id')
        payment.amount = request.POST.get('amount')
        payment.payment_date = request.POST.get('payment_date')
        payment.payment_method = request.POST.get('payment_method')
        payment.status = request.POST.get('status')

        payment.save()
        return redirect('payment_list')
    else:
        sessions = Session.objects.all()
        clients = Client.objects.all()


        payment_method_choices = [
            ('Банковская карта', 'Банковская карта'),
            ('Наличные', 'Наличные'),
            ('Безналичный расчет', 'Безналичный расчет'),
        ]


        status_choices = Payment.STATUS_CHOICES

        return render(request, 'payments/form.html', {
            'payment': payment,
            'action': 'edit',
            'sessions': sessions,
            'clients': clients,
            'status_choices': status_choices,
            'payment_method_choices': payment_method_choices,
        })


@login_required
def payment_delete(request, pk):

    payment = get_object_or_404(Payment, pk=pk)

    if request.method == 'POST':
        payment_id = payment.id
        payment.delete()
        messages.success(request, f'Платеж #{payment_id} успешно удален!')
        return redirect('payment_list')

    return render(request, 'payments/confirm_delete.html', {'payment': payment})




@login_required
def copyright_list(request):

    copyrights = Copyright.objects.select_related('client').all().order_by('-registration_date')

    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    expired_filter = request.GET.get('expired_filter', '')


    if query:
        copyrights = copyrights.filter(
            Q(registration_number__icontains=query) |
            Q(client__full_name__icontains=query)

        )


    if status:
        copyrights = copyrights.filter(status=status)


    if expired_filter == 'yes':

        copyrights = copyrights.filter(expiration_date__lt=date.today())
    elif expired_filter == 'no':

        copyrights = copyrights.filter(expiration_date__gte=date.today())


    status_choices = [
        ('Активно', 'Активно'),
        ('Истекло', 'Истекло'),
        ('Приостановлено', 'Приостановлено'),
    ]


    context = {
        'copyrights': copyrights,
        'query': query,
        'status': status,
        'expired_filter': expired_filter,
        'status_choices': status_choices,
        'today': date.today(),
    }

    return render(request, 'copyrights/list.html', context)


@login_required
def copyright_create(request):
    from django.db import connection
    from datetime import date as dt

    if request.method == 'POST':
        client_id = request.POST.get('client_id')
        registration_number = request.POST.get('registration_number')
        registration_date = request.POST.get('registration_date')
        expiration_date = request.POST.get('expiration_date')
        status = request.POST.get('status')


        with connection.cursor() as cursor:
            cursor.execute(
                'INSERT INTO myApp_copyright (client_id, registration_number, registration_date, expiration_date, status, date) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                [client_id, registration_number, registration_date, expiration_date, status, registration_date]
            )

        return redirect('copyright_list')
    else:
        clients = Client.objects.all()


        status_choices = [
            ('Активно', 'Активно'),
            ('Истекло', 'Истекло'),
            ('Приостановлено', 'Приостановлено'),
        ]

        return render(request, 'copyrights/form.html', {
            'action': 'create',
            'clients': clients,
            'status_choices': status_choices,
        })
@login_required
def copyright_list(request):
    from datetime import date


    copyrights = Copyright.objects.raw(
        'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
        'FROM myApp_copyright '
        'ORDER BY registration_date DESC'
    )


    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    expired_filter = request.GET.get('expired_filter', '')


    if query:
        copyrights = Copyright.objects.raw(
            'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
            'FROM myApp_copyright '
            'WHERE registration_number LIKE %s OR EXISTS ('
            '    SELECT 1 FROM myApp_client WHERE myApp_client.id = myApp_copyright.client_id AND myApp_client.full_name LIKE %s'
            ') '
            'ORDER BY registration_date DESC',
            ['%' + query + '%', '%' + query + '%']
        )


    if status:
        copyrights = Copyright.objects.raw(
            'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
            'FROM myApp_copyright '
            'WHERE status = %s '
            'ORDER BY registration_date DESC',
            [status]
        )


    if expired_filter == 'yes':
        copyrights = Copyright.objects.raw(
            'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
            'FROM myApp_copyright '
            'WHERE expiration_date < CURDATE() '
            'ORDER BY registration_date DESC'
        )
    elif expired_filter == 'no':
        copyrights = Copyright.objects.raw(
            'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
            'FROM myApp_copyright '
            'WHERE expiration_date >= CURDATE() '
            'ORDER BY registration_date DESC'
        )


    status_choices = [
        ('Активно', 'Активно'),
        ('Истекло', 'Истекло'),
        ('Приостановлено', 'Приостановлено'),
    ]


    context = {
        'copyrights': copyrights,
        'query': query,
        'status': status,
        'expired_filter': expired_filter,
        'status_choices': status_choices,
        'today': date.today(),
    }

    return render(request, 'copyrights/list.html', context)


def copyright_edit(request, copyright_id):
    from django.db import connection

    if request.method == 'POST':
        client_id = request.POST.get('client_id')
        registration_number = request.POST.get('registration_number')
        registration_date = request.POST.get('registration_date')
        expiration_date = request.POST.get('expiration_date')
        status = request.POST.get('status')


        with connection.cursor() as cursor:
            cursor.execute(
                'UPDATE myApp_copyright '
                'SET client_id = %s, registration_number = %s, registration_date = %s, expiration_date = %s, status = %s, date = %s '
                'WHERE id = %s',
                [client_id, registration_number, registration_date, expiration_date, status, registration_date,
                 copyright_id]
            )

        return redirect('copyright_list')
    else:

        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT id, client_id, registration_number, registration_date, expiration_date, status, date '
                'FROM myApp_copyright '
                'WHERE id = %s',
                [copyright_id]
            )
            row = cursor.fetchone()

        if not row:
            return redirect('copyright_list')

        copyright = {
            'id': row[0],
            'client_id': row[1],
            'registration_number': row[2],
            'registration_date': row[3],
            'expiration_date': row[4],
            'status': row[5],
        }

        clients = Client.objects.all()


        status_choices = [
            ('Активно', 'Активно'),
            ('Истекло', 'Истекло'),
            ('Приостановлено', 'Приостановлено'),
        ]

        return render(request, 'copyrights/form.html', {
            'copyright': copyright,
            'action': 'edit',
            'clients': clients,
            'status_choices': status_choices,
        })

@login_required
def copyright_delete(request, copyright_id):
    from django.db import connection

    if request.method == 'POST':

        with connection.cursor() as cursor:
            cursor.execute(
                'DELETE FROM myApp_copyright WHERE id = %s',
                [copyright_id]
            )

        return redirect('copyright_list')
    else:

        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT id, registration_number '
                'FROM myApp_copyright '
                'WHERE id = %s',
                [copyright_id]
            )
            row = cursor.fetchone()

        if not row:
            return redirect('copyright_list')

        copyright = {
            'id': row[0],
            'registration_number': row[1],
        }

        return render(request, 'copyrights/confirm_delete.html', {'copyright': copyright})



@login_required
@user_passes_test(is_admin)
def admin_panel(request):

    users = User.objects.all().order_by('-date_joined')


    total_users = users.count()
    active_users = users.filter(is_active=True).count()
    staff_users = users.filter(is_staff=True).count()
    superuser_count = users.filter(is_superuser=True).count()

    context = {
        'users': users,
        'total_users': total_users,
        'active_users': active_users,
        'staff_users': staff_users,
        'superuser_count': superuser_count,
    }

    return render(request, 'admin_panel.html', context)


@login_required
@user_passes_test(is_admin)
def admin_delete_user(request, user_id):

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        username = user.username


        try:

            Client.objects.filter(user=user).delete()


            Producer.objects.filter(user=user).delete()


            Session.objects.filter(client__user=user).delete()


            Track.objects.filter(session__client__user=user).delete()


            Payment.objects.filter(client__user=user).delete()


            Copyright.objects.filter(client__user=user).delete()


            user.delete()

            messages.success(request, f'Пользователь "{username}" и все его записи успешно удалены.')
        except Exception as e:
            messages.error(request, f'Ошибка при удалении пользователя: {str(e)}')

        return redirect('admin_panel')

    return render(request, 'confirm_delete_user.html', {'user': user})


@login_required
@user_passes_test(is_admin)
def admin_delete_all_user_records(request, user_id):

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        username = user.username

        try:

            client_count = Client.objects.filter(user=user).delete()[0]

            producer_count = Producer.objects.filter(user=user).delete()[0]

            session_count = Session.objects.filter(client__user=user).delete()[0]

            track_count = Track.objects.filter(session__client__user=user).delete()[0]

            payment_count = Payment.objects.filter(client__user=user).delete()[0]

            copyright_count = Copyright.objects.filter(client__user=user).delete()[0]

            total_deleted = client_count + producer_count + session_count + track_count + payment_count + copyright_count

            messages.success(request, f'Удалено {total_deleted} записей пользователя "{username}".')
        except Exception as e:
            messages.error(request, f'Ошибка при удалении записей: {str(e)}')

        return redirect('admin_panel')

    return render(request, 'confirm_delete_user_records.html', {'user': user})


@login_required
def user_profile(request):
    client = None
    producer = None

    try:
        client = Client.objects.get(user=request.user)
    except:
        pass

    try:
        producer = Producer.objects.get(user=request.user)
    except:
        pass

    context = {
        'client': client,
        'producer': producer,
    }
    return render(request, 'user_profile.html', context)