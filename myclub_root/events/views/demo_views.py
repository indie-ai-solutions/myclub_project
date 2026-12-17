from django.shortcuts import render
from django.http import HttpResponse, HttpResponseRedirect
from django.http import JsonResponse
from django.http import FileResponse
from django.utils import timezone
from django.template import RequestContext, Template
from django.views.generic.base import TemplateView
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic.dates import ArchiveIndexView, MonthArchiveView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin

from datetime import datetime as dt
import io
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
import csv # Import the csv module
from events.models import Venue, MyClubUser, Event
from events.forms import CommitteeForm
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.forms import formset_factory, modelformset_factory

def gen_text(request):
    response = HttpResponse(content_type='text/plain')
    response['Content-Disposition'] = 'attachment; filename="bart.txt"'
    lines = [
        "I will not expose the ignorance of the faculty.\n",
        "I will not conduct my own fire drills.\n",
        "I will not prescribe medication.\n",
    ]
    response.writelines(lines)
    return response

def gen_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="venues.csv"'
    writer = csv.writer(response)
    venues = Venue.venues.all()
    writer.writerow(['Venue Name', 'Address', 'Phone', 'Email'])
    for venue in venues:
        writer.writerow([venue.name, venue.address, venue.phone, venue.email_address])    
    return response

def gen_json(request):
    venues = list(Venue.venues.values('name', 'address', 'phone', 'email_address'))
    return JsonResponse({'venues': venues})

def gen_pdf(request):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter, bottomup=0)
    textob = c.beginText()
    textob.setTextOrigin(inch, inch)
    textob.setFont("Helvetica-Oblique", 14)
    lines = [
        "I will not expose the ignorance of the faculty.",
        "I will not conduct my own fire drills.",
        "I will not prescribe medication.",
    ]
    for line in lines:
        textob.textLine(line)
    c.drawText(textob)
    c.showPage()
    c.save()
    buf.seek(0)
    return FileResponse(buf, as_attachment=True, filename='bart.pdf')

def template_demo(request):
    tz = timezone.get_current_timezone()
    empty_list = []
    color_list = ['red', 'green', 'blue', 'yellow']
    somevar = 5
    anothervar = 21
    today = timezone.now()
    past = dt(1985, 11, 5, tzinfo=tz)
    future = dt(2035, 11, 5, tzinfo=tz)
    best_bands = [
        {'name': 'The Angels', 'country': 'Australia'},
        {'name': 'AC/DC', 'country': 'Australia'},
        {'name': 'Nirvana', 'country': 'USA'},
        {'name': 'The Offspring', 'country': 'USA'},
        {'name': 'Iron Maiden', 'country': 'UK'},
        {'name': 'Rammstein', 'country': 'Germany'},
    ]
    aussie_bands = ['Australia', ['The Angels', 'AC/DC', 'The Living End']]
    venues = list(Venue.venues.values('name', 'address', 'zip_code'))
    return render(request,
        'events/template_demo.html',
        {
            'somevar': somevar,
            'anothervar': anothervar,
            'empty_list': empty_list,
            'color_list': color_list,
            'best_bands': best_bands,
            'today': today,
            'past': past,
            'future': future,
            'aussie_bands': aussie_bands,
            'venues': venues,
        }
    )

def my_processor(request):
    return {
        'foo': 'foo',
        'bar': 'bar',
        'baz': 'baz',
    }


def context_demo(request):
    # template = Template('{{ user }}<br>{{ perms }}<br>{{ request }}<br>{{ messages }}')
    # template = Template('{{ LANGUAGE_CODE }}<br>{{ LANGUAGE_BIDI }}')
    template = Template('{{ foo }}<br>{{ bar }}<br>{{ baz }}')
    con = RequestContext(request, processors=[my_processor])
    return HttpResponse(template.render(con))

class TemplateViewDemo(TemplateView):

    template_name = "events/cbv_demo.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Testing The TemplateView CBV"
        return context

class ListViewDemo(ListView):
    model = Event
    context_object_name = 'all_events'


class DetailViewDemo(DetailView):
    model = Event
    context_object_name = 'event'

class CreateViewDemo(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    
    model = Event
    fields = ['name', 'event_date', 'description']
    success_url = reverse_lazy('show-events')

    def get_success_message(self, cleaned_data):
        return f"Event '{cleaned_data['name']}' was added."

class UpdateViewDemo(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    
    model = Event
    fields = ['name', 'event_date', 'description']
    template_name_suffix = '_update_form'
    success_url = reverse_lazy('show-events')

    def get_success_message(self, cleaned_data):
        return f"Event '{cleaned_data['name']}' was updated."

class DeleteViewDemo(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    
    model = Event
    context_object_name = 'event'
    success_url = reverse_lazy('show-events')

    def get_success_message(self, cleaned_data):
        return f"Event '{cleaned_data['name']}' was deleted."

class ArchiveIndexViewDemo(ArchiveIndexView):
    model=Event 
    date_field="event_date"
    allow_future = True


class MonthArchiveViewDemo(MonthArchiveView):
    queryset = Event.events.all()
    date_field="event_date"
    context_object_name = 'event_list'
    allow_future = True
    month_format = '%m'

def committee_formset(request):
    committee_formset = formset_factory(CommitteeForm, extra=3)
    if request.method == 'POST':
        formset = committee_formset(request.POST)
        if formset.is_valid():
            # process the form
            pass
    else:
        formset = committee_formset()
    return render(request, 'events/committee.html', {'formset': formset})

def quickedit_events(request):
    EventsFormSet = modelformset_factory(
        Event, 
        fields=('name', 'event_date'),
        extra=0
    )
    qry = Event.events.all().order_by('event_date')
    pg = Paginator(qry, 4)
    page = request.GET.get('page')
    try:
        event_records = pg.page(page)
    except PageNotAnInteger:
        event_records = pg.page(1)
    except EmptyPage:
        event_records = pg.page(pg.num_pages)
    if request.method == 'POST':
        formset = EventsFormSet(request.POST)
        if formset.is_valid():
            formset.save()
            return_url = '/allevents/'
            if 'page' in request.GET:
                return_url += '?page=' + request.GET['page']
            return HttpResponseRedirect(return_url)
    else:
        page_qry = qry.filter(id__in=[event.id for event in event_records])
        formset = EventsFormSet(queryset=page_qry)

    context = {'event_records': event_records, 'formset': formset}
    return render(request, 'events/all_events.html', context)