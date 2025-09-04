from django import forms
from .models import TimeLog
from django.utils import timezone

class TimeLogForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)  # 👈 extract user
        super(TimeLogForm, self).__init__(*args, **kwargs)

    class Meta:
        model = TimeLog
        fields = ['date', 'login_time', 'logout_time', 'break_in_time', 'break_out_time']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'login_time': forms.TimeInput(attrs={'type': 'time'}),
            'logout_time': forms.TimeInput(attrs={'type': 'time'}),
            'break_in_time': forms.TimeInput(attrs={'type': 'time'}),
            'break_out_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        super().clean()
        login_time = self.cleaned_data.get('login_time')
        logout_time = self.cleaned_data.get('logout_time')
        break_in_time = self.cleaned_data.get('break_in_time')
        break_out_time = self.cleaned_data.get('break_out_time')
        date = self.cleaned_data.get('date')
        today = timezone.now().date()

        # UNIQUE CONSTRAINTS (now uses self.user)
        if self.user and date:
            existing_log = TimeLog.objects.filter(user=self.user, date=date).first()
            if existing_log and existing_log.pk != self.instance.pk:
                raise forms.ValidationError("Log for this date already exists.")

        if login_time and logout_time and login_time > logout_time:
            raise forms.ValidationError("Login time cannot be later than logout time.")

        if break_in_time and break_out_time and break_in_time > break_out_time:
            raise forms.ValidationError("Break in time cannot be later than break out time.")

        if date and date > today:
            raise forms.ValidationError("Date cannot be in the future.")

        # Weekend restrictions
        if date:
            weekday = date.weekday()
            if weekday == 6:
                raise forms.ValidationError("Sunday is not a working day.")
            if weekday == 5:
                saturdays = [d for d in range(1, date.day + 1) if date.replace(day=d).weekday() == 5]
                if len(saturdays) in [1, 3]:
                    raise forms.ValidationError("Odd Saturday is not a working day.")

        return self.cleaned_data


class ExcelUploadForm(forms.Form):
    excel_file = forms.FileField(label = "Upload Excel File")