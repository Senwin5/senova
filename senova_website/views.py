from django.shortcuts import render

# Create your views here.
from django.shortcuts import render


def home(request):
    return render(request, 'senova/home.html')


def about(request):
    return render(request, 'senova/about.html')


def support(request):
    return render(request, 'senova/support.html')


def contact(request):
    return render(request, 'senova/contact.html')


def terms(request):
    return render(request, 'senova/terms.html')


def privacy(request):
    return render(request, 'senova/privacy.html')


def faq(request):
    return render(request, 'senova/faq.html')


def delete_account(request):
    return render(request, 'senova/delete_account.html')