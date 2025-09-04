from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from datetime import date,datetime, timedelta
from calendar import monthrange
from .models import TimeLog
from django.db.models import Sum
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
from io import BytesIO
import base64
import calendar
from .forms import TimeLogForm
from django.http import HttpResponse
import csv
import openpyxl
from django.contrib import messages
from .forms import ExcelUploadForm
from django.contrib.auth.models import User
import matplotlib.ticker as ticker

@login_required
def dashboard_view(request):
    today = date.today()
    user = request.user

    # Get selected month from GET param (format: 'YYYY-MM'), else use current
    month_str = request.GET.get('month')
    if month_str:
        try:
            selected_year, selected_month = map(int, month_str.split('-'))
        except ValueError:
            selected_year, selected_month = today.year, today.month
    else:
        selected_year, selected_month = today.year, today.month

    # Get number of days in the selected month
    _, days_in_month = monthrange(selected_year, selected_month)

    # Constants
    TARGET_PER_DAY = timedelta(hours=8, minutes=40)

    # Calculate total working days and days left (in one loop)
    total_working_days = 0
    days_left = 0
    saturday_count = 0
    target_status = False

    for day in range(1, days_in_month + 1):
        current = date(selected_year, selected_month, day)
        weekday = current.weekday()  # Monday = 0, Sunday = 6

        if weekday == 6:
            continue  # skip Sundays

        if weekday == 5:  # Saturday
            saturday_count += 1
            if saturday_count % 2 == 1:
                continue  # skip odd Saturdays

        # Valid working day
        total_working_days += 1

        if current >= today:
            days_left += 1

    # Logs for selected month
    logs = TimeLog.objects.filter(
        user=user,
        date__year=selected_year,
        date__month=selected_month
    )

    # Count logs
    log_count = logs.count()

    # Sum of total workhours in the selected month
    total_duration = logs.aggregate(Sum('work_hours'))['work_hours__sum'] or timedelta()
    total_seconds = int(total_duration.total_seconds())
    total_hours = total_seconds // 3600
    total_minutes = (total_seconds % 3600) // 60
    formatted_total_duration = f"{total_hours} hrs {total_minutes} mins"

    #Leaves taken this month
    leaves = total_working_days - days_left - log_count

    # Compute Monthly Target Hours
    monthly_target = TARGET_PER_DAY * (total_working_days-leaves)
    target_total_seconds = int(monthly_target.total_seconds())
    target_total_hours = target_total_seconds // 3600
    target_total_minutes = (target_total_seconds % 3600) // 60
    formatted_monthly_target = f"{target_total_hours} hrs {target_total_minutes} mins"
    
    diff_in_target = monthly_target - total_duration
    if diff_in_target == timedelta(0) or diff_in_target == monthly_target:
        diff_in_target = TARGET_PER_DAY
        target_status = True
        overtime = timedelta(0)
    else:
        if selected_month == today.month and selected_year == today.year:
            diff_in_target = diff_in_target / (days_left)
        overtime = diff_in_target - TARGET_PER_DAY
    if log_count > 0:
        average_hours = (total_duration / log_count)
        #Convert diff_in_target to hours and minutes
        average_hours_seconds = int(average_hours.total_seconds())
        average_hours_hours = average_hours_seconds // 3600
        average_hours_minutes = (average_hours_seconds % 3600) // 60
        formatted_average_hours = f"{average_hours_hours} hrs {average_hours_minutes} mins"
    else:
        formatted_average_hours = f"0 hrs 0 mins"

    #Convert diff_in_target to hours and minutes
    diff_in_target_seconds = int(diff_in_target.total_seconds())
    diff_in_target_hours = diff_in_target_seconds // 3600
    diff_in_target_minutes = (diff_in_target_seconds % 3600) // 60
    formatted_diff_in_target = f"{diff_in_target_hours} hrs {diff_in_target_minutes} mins"
    
    if overtime > timedelta(0):
        #Convert overtime_hours to hours and minutes
        overtime_seconds = int(overtime.total_seconds())
        overtime_hours = overtime_seconds // 3600
        overtime_minutes = (overtime_seconds % 3600) // 60
        formatted_overtime = f"{overtime_hours} hrs {overtime_minutes} mins"
    else:
        formatted_overtime = "You are on Right Track"
        target_status = True

    #Check if Selected month is yet to come
    if (selected_month > today.month and selected_year == today.year) or selected_year > today.year:
        formatted_overtime = "This month is yet to come"
        target_status = "NA"
        formatted_diff_in_target = "This month is yet to come"

    # Context to template
    context = {
        'selected_month': selected_month,
        'selected_year': selected_year,
        'days_left': days_left,
        'log_count': log_count,
        'total_worked_duration': formatted_total_duration,
        'avg_workhours' : formatted_average_hours,
        'total_working_days': total_working_days,
        'monthly_target_hours': formatted_monthly_target,
        'leaves' : leaves,
        'target_status' : target_status,
        'target_diff': formatted_diff_in_target,
        'overtime' : formatted_overtime,
    }

    return render(request, 'dashboard.html', context)

# @login_required
# def analytics_view(request):
#     user = request.user
#     today = date.today()

#     month_str = request.GET.get("month")

#     if month_str:
#         try:
#             selected_year, selected_month = map(int, month_str.split("-"))
#         except ValueError:
#             selected_year, selected_month = today.year, today.month
#     else:
#         selected_year, selected_month = today.year, today.month

#     #Get Logs for selected month
#     logs = TimeLog.objects.filter(
#         user=user,
#         date__year=selected_year,
#         date__month=selected_month
#     ).order_by('date')

#     #Prepare data for plot
#     x_days = []
#     y_hours = []

#     for log in logs:
#         x_days.append(log.date.day)
#         if log.work_hours:
#             hours = log.work_hours.total_seconds() / 3600
#         else:
#             hours = 0
#         y_hours.append(hours)

#     #Create a Bar Plot
#     plt.figure(figsize=(10, 6))
#     plt.bar(x_days, y_hours, color='skyblue')
#     plt.xlabel("Day of the Month")
#     plt.ylabel("Work Hours")
#     plt.title(f'Work Hours in {calendar.month_name[selected_month]} {selected_year}')
#     plt.tight_layout()

#     #Convert plot to image
#     buffer = BytesIO()
#     plt.savefig(buffer, format='png')
#     buffer.seek(0)
#     image_png = buffer.getvalue()
#     buffer.close()

#     chart = base64.b64encode(image_png).decode('utf-8')
#     plt.close()

#     context = {
#         'chart': chart,
#         'selected_month': selected_month,
#         'selected_year': selected_year,
#     }
#     return render(request, 'analytics.html', context)

@login_required
def analytics_view(request):
    user = request.user
    today = date.today()

    # Parse selected month and year
    month_str = request.GET.get("month")
    if month_str:
        try:
            selected_year, selected_month = map(int, month_str.split("-"))
        except ValueError:
            selected_year, selected_month = today.year, today.month
    else:
        selected_year, selected_month = today.year, today.month

    # Get logs for selected month
    logs = TimeLog.objects.filter(
        user=user,
        date__year=selected_year,
        date__month=selected_month
    )

    # Create a mapping of {day: hours}
    log_data = {}
    for log in logs:
        day = log.date.day
        if log.work_hours:
            hours = log.work_hours.total_seconds() / 3600
            log_data[day] = hours

    # All days in the selected month
    num_days = calendar.monthrange(selected_year, selected_month)[1]
    all_days = list(range(0, num_days + 2))

    # Plot setup with glassmorphism-friendly style
    plt.figure(figsize=(12, 6), facecolor='none')

    # Only plot bars for days with logs
    bar_days = list(log_data.keys())
    bar_hours = list(log_data.values())

    ax = plt.gca()
    ax.set_facecolor('none')  # Transparent axes background

    # Bar color and border for better visibility
    plt.bar(bar_days, bar_hours, color='#7FDBFF', edgecolor='black', linewidth=0.7)

    # Remove spines or make them minimal
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('black')
    ax.spines['bottom'].set_color('black')

    # Tick color
    ax.tick_params(colors='black')

    # Set all days as x-axis ticks
    plt.xticks(all_days, color='black')
    plt.yticks(color='black')
    ax.xaxis.set_major_locator(ticker.FixedLocator(all_days))

    # Labels and title
    plt.xlabel("Day of the Month", color='black', fontsize=12)
    plt.ylabel("Work Hours", color='black', fontsize=12)
    plt.title(f'Work Hours in {calendar.month_name[selected_month]} {selected_year}', color='black', fontsize=14)

    # Subtle grid lines
    plt.grid(axis='y', linestyle='--', linewidth=0.4, color='black', alpha=0.2)

    plt.tight_layout()

    # Convert to image
    buffer = BytesIO()
    plt.savefig(buffer, format='png', transparent=True)
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    chart = base64.b64encode(image_png).decode('utf-8')
    plt.close()

    context = {
        'chart': chart,
        'selected_month': selected_month,
        'selected_year': selected_year,
    }
    return render(request, 'analytics.html', context)

@login_required
def add_timelog_view(request):
    if request.method == 'POST':
        form = TimeLogForm(request.POST,user = request.user)
        if form.is_valid():
            timelog = form.save(commit=False)
            timelog.user = request.user  # 🔥 Assign the user here
            total_time = (datetime.combine(timelog.date, timelog.logout_time) - datetime.combine(timelog.date, timelog.login_time))
            break_time = (datetime.combine(timelog.date, timelog.break_out_time) - datetime.combine(timelog.date, timelog.break_in_time))
            timelog.work_hours = total_time - break_time
            # ✅ Show success message
            messages.success(request, "✅ Time log added successfully!")
            timelog.save()
    else:
        form = TimeLogForm(user = request.user)
    
    return render(request, 'add_timelog.html', {'form': form})

from datetime import datetime

@login_required
def view_logs(request):
    month = request.GET.get('month')
    logs = TimeLog.objects.filter(user=request.user)

    # Filter by selected month
    if month:
        try:
            selected_date = datetime.strptime(month, '%Y-%m')
            logs = logs.filter(date__year=selected_date.year, date__month=selected_date.month)
        except ValueError:
            messages.error(request, "Invalid month format. Please use YYYY-MM.")

    logs = logs.order_by('-date')

    formatted_logs = []
    for log in logs:
        if log.work_hours:
            total_seconds = int(log.work_hours.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            formatted_duration = f"{hours} hrs {minutes} mins"
        else:
            formatted_duration = "-"

        formatted_logs.append({
            'date': log.date,
            'login_time': log.login_time,
            'logout_time': log.logout_time,
            'break_in_time': log.break_in_time,
            'break_out_time': log.break_out_time,
            'work_hours': formatted_duration,
        })

    return render(request, 'view_logs.html', {
        'logs': formatted_logs,
        'selected_month': month or '',
    })

@login_required
def download_timelogs_csv(request):
    logs = TimeLog.objects.filter(user=request.user).order_by('-date')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="time_logs.csv"'

    writer = csv.writer(response)
    writer.writerow(['Date', 'Login Time', 'Logout Time', 'Break In', 'Break Out', 'Work Hours'])

    for log in logs:
        writer.writerow([
            log.date,
            log.login_time,
            log.logout_time,
            log.break_in_time,
            log.break_out_time,
            log.work_hours if log.work_hours else '',
        ])

    return response

@login_required
def bulk_upload_logs(request):
    if request.method == 'POST' and request.FILES.get('xlsx_file'):
        file = request.FILES['xlsx_file']

        # Load Excel file
        wb = openpyxl.load_workbook(file)
        sheet = wb.active

        headers = [cell.value for cell in sheet[1]]
        expected_headers = ['Date', 'Login Time', 'Logout Time', 'Break Out', 'Break In']
        if headers != expected_headers:
            messages.error(request, f"Invalid headers. Expected: {', '.join(expected_headers)}")
            return redirect('bulk_upload_logs')

        created_count = 0
        skipped_count = 0

        # Function to safely parse time
        def parse_time(value):
            try:
                return datetime.strptime(str(value), "%H:%M").time()
            except ValueError:
                try:
                    return datetime.strptime(str(value), "%H:%M:%S").time()
                except ValueError:
                    raise ValueError(f"Time format not recognized: {value}")

        for row in sheet.iter_rows(min_row=2, values_only=True):
            try:
                # Safely parse date
                cell_date = row[0]
                if isinstance(cell_date, datetime):
                    date = cell_date.date()
                else:
                    date = datetime.strptime(str(cell_date), '%Y-%m-%d').date()
                
                # ⛔ Skip Sundays
                if date.weekday() == 6:
                    continue

                # ⛔ Skip 1st, 3rd, 5th Saturdays
                if date.weekday() == 5:
                    saturdays = [d for d in range(1, date.day + 1)
                                if datetime(date.year, date.month, d).weekday() == 5]
                    saturday_number = len(saturdays)
                    if saturday_number in [1, 3, 5]:
                        continue
                
                login_time = parse_time(row[1])
                logout_time = parse_time(row[2])
                break_out = parse_time(row[4])
                break_in = parse_time(row[3])

                # Skip duplicate
                if TimeLog.objects.filter(user=request.user, date=date).exists():
                    skipped_count += 1
                    continue

                log=TimeLog(
                    user=request.user,
                    date=date,
                    login_time=login_time,
                    logout_time=logout_time,
                    break_out_time=break_out,
                    break_in_time=break_in,
                )
                log.save()
                created_count += 1

            except Exception as e:
                messages.error(request, f"⚠ Error in row {row[0]}: {e}")

        messages.success(request, f"✅ Imported: {created_count}, Skipped: {skipped_count} (duplicates)")

    return render(request, 'bulk_upload_logs.html')

@login_required
def download_template(request):
    # Create response object for CSV
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="timesheet_template.csv"'

    writer = csv.writer(response)
    
    # Write header
    writer.writerow(['Date', 'Login Time', 'Logout Time', 'Break Out', 'Break In'])
    
    # Optional: example row
    writer.writerow(['2025-06-18', '09:00', '18:00', '13:00', '14:00'])

    return response
