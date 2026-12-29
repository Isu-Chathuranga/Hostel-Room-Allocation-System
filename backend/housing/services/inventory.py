from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from housing.models import Hostel, Room, Allocation
from housing.selectors.availability import balance, room_balances
from housing.serializers.hostel import HostelInput

@transaction.atomic#to add another feature to function
def save_hostel(*,actor,values,instance_id=None):
  require_permission(actor,"inventory.write ")
  hostel=None
  if instance_id is not None:
        hostel=get_or_404(Hostel.objects.select_for_update(),pk=instance_id)
  form = HostelInput(data=values,partial=hostel is not None)
  form.is_valid(raise_exception=True)
  data=form.validate_data

  if hostel is None:
      hostel=Hostel()
  code=data.get("code",hostel.code)
  if Hostel.objects.filer(code_iexact=code).exclude(pk=hostel.pk).exists():
    raise conflict("Hostel with this code already exists.")
  if hostel.pk and code.uppper()!=hostel.code.upper():
    list(Room.objects.select_for_update().filter(hostel_id=hostel.pk).order_by("pk"))
    if Allocation.object.filter(room__hostel_id=hostel.pk).exists():
       raise conflict("identifier_in_use")
    hostel.code=code
    hostel.name=data.get("name",hostel.name)
    #save to database
    try:
       with transaction.atomic():#start database transaction
          hostel.save()
    except IntegrityError:
       raise conflict("Hostel with this code already exists.")
    return hostel
  #delete existing hostel
@transaction.atomic
def delete_hostel(*,actor,instance_id):
   require_permision(actor,"records.delete")
   hostel=get_or_404(Hostel.objects.select_for_update(),pk=instance_id)
   if Room.objects.filter(hostel_id=hostel.pk).exists():
      raise conflict("record in use.")

   try:
      hostel.delete()
   except ProtectedError:
        raise conflict("record in use.")
