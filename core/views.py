from datetime import datetime, timedelta
from io import BytesIO
import random

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import (
    Case, CharField, Count, F, Q, Sum, Value, When, Window,
)
from django.db.models.functions import RowNumber
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from .forms import (
    AdminInventoryItemForm,
    DonationForm,
    InventoryItemForm,
    PredictionForm,
    ProfileForm,
    SignupForm,
    UserPasswordChangeForm,
    LocalEventForm,
    FoodPreparationPlanForm,
    ForgotPasswordEmailForm,
    OTPPasswordResetForm,
    OTPVerifyForm,
    NGOSignupForm,
)
from .ai import EcoWasteAI, FoodDemandAI
from .models import (
    Donations, 
    InventoryItems, 
    NGOResponse,
    Notification,
    Predictions, 
    WasteRecords,
    LocalEvent,
    DemandPrediction,
    FoodPreparationPlan,
    User,
)


def _inventory_expiry_time(item):
    if not item:
        return None
    return timezone.make_aware(datetime.combine(item.expiry_date, datetime.min.time()))


def _create_notification(message, donation=None, user=None, target_role=''):
    return Notification.objects.create(
        user=user,
        donation=donation,
        target_role=target_role,
        message=message,
    )


def _restore_donation_inventory(donation):
    if not donation.item:
        return
    item = donation.item
    item.quantity += donation.quantity
    if item.status == 'Donated':
        item.status = 'Active'
        item.refresh_status(save=False)
    item.save(update_fields=['quantity', 'status'])


def _refresh_inventory(inventory_items):
    today = timezone.localdate()
    inventory_items.exclude(status__in=['Used', 'Donated']).update(
        status=Case(
            When(expiry_date__lt=today, then=Value('Expired')),
            When(
                expiry_date__lte=today + timedelta(days=InventoryItems.EXPIRING_SOON_DAYS),
                then=Value('Expiring Soon'),
            ),
            default=Value('Active'),
            output_field=CharField(),
        )
    )


def _save_or_update_inventory_item(form, user):
    item_name = form.cleaned_data['item_name'].strip()
    existing_item = InventoryItems.objects.filter(
        user=user,
        item_name__iexact=item_name,
    ).order_by('id').first()

    if existing_item:
        existing_item.item_name = item_name
        existing_item.category = form.cleaned_data['category']
        existing_item.quantity = form.cleaned_data['quantity']
        existing_item.expiry_date = form.cleaned_data['expiry_date']
        existing_item.status = 'Active'
        existing_item.save(update_fields=['item_name', 'category', 'quantity', 'expiry_date', 'status'])
        existing_item.refresh_status()
        return existing_item, False

    item = form.save(commit=False)
    item.user = user
    item.save()
    item.refresh_status()
    return item, True


def _create_waste_records(user):
    today = timezone.localdate()
    expired_items = InventoryItems.objects.filter(user=user, status='Expired')
    existing_item_ids = WasteRecords.objects.filter(user=user).values('item_id')
    WasteRecords.objects.bulk_create(
        [
            WasteRecords(
                user=user,
                item_id=item_id,
                date=today,
                quantity_wasted=quantity,
            )
            for item_id, quantity in expired_items.exclude(id__in=existing_item_ids).values_list('id', 'quantity')
        ],
        ignore_conflicts=True,
    )


def _current_inventory_waste_items(user):
    """Return inventory rows that currently match the waste chart data."""
    return InventoryItems.objects.filter(
        user=user,
        status__in=['Expired', 'Expiring Soon'],
    ).order_by('expiry_date', 'item_name')


def _current_inventory_waste_breakdown(user):
    """Build chart labels and values from current at-risk inventory rows."""
    at_risk_items = _current_inventory_waste_items(user)
    labels = [item.item_name for item in at_risk_items]
    values = [float(item.quantity) for item in at_risk_items]

    return labels, values


def _pdf_escape(value):
    text = str(value)
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def _wrap_pdf_text(text, max_chars=92):
    words = str(text).split()
    lines = []
    current = ''

    for word in words:
        candidate = f'{current} {word}'.strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)
    return lines or ['']


def _build_simple_pdf(title, lines):
    """Create a lightweight text PDF without external PDF libraries."""
    page_width = 612
    page_height = 792
    margin_x = 54
    line_height = 14
    y = page_height - 60
    stream_lines = ['BT', '/F1 18 Tf', f'{margin_x} {y} Td', f'({_pdf_escape(title)}) Tj']
    y -= 30
    stream_lines.extend(['/F1 10 Tf', f'{margin_x} {y} Td'])

    for line in lines:
        wrapped_lines = _wrap_pdf_text(line)
        for wrapped in wrapped_lines:
            if y < 54:
                stream_lines.append('(Continued on next generated section.) Tj')
                y = page_height - 60
                stream_lines.extend(['ET', 'BT', '/F1 10 Tf', f'{margin_x} {y} Td'])
            stream_lines.append(f'({_pdf_escape(wrapped)}) Tj')
            stream_lines.append(f'0 -{line_height} Td')
            y -= line_height
        if not line:
            stream_lines.append(f'0 -{line_height // 2} Td')
            y -= line_height // 2

    stream_lines.append('ET')
    stream = '\n'.join(stream_lines).encode('latin-1', errors='replace')

    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Length ' + str(len(stream)).encode('ascii') + b' >>\nstream\n' + stream + b'\nendstream',
    ]

    pdf = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f'{index} 0 obj\n'.encode('ascii'))
        pdf.extend(obj)
        pdf.extend(b'\nendobj\n')

    xref_position = len(pdf)
    pdf.extend(f'xref\n0 {len(objects) + 1}\n'.encode('ascii'))
    pdf.extend(b'0000000000 65535 f \n')
    for offset in offsets[1:]:
        pdf.extend(f'{offset:010d} 00000 n \n'.encode('ascii'))
    pdf.extend(
        f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF'.encode('ascii')
    )
    return bytes(pdf)


def _load_pdf_font(size, bold=False):
    font_names = ['arialbd.ttf', 'Arial Bold.ttf'] if bold else ['arial.ttf', 'Arial.ttf']
    font_names.extend(['DejaVuSans-Bold.ttf'] if bold else ['DejaVuSans.ttf'])
    for font_name in font_names:
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _draw_wrapped_text(draw, xy, text, font, fill, max_width, line_gap=6):
    x, y = xy
    words = str(text).split()
    lines = []
    current = ''

    for word in words:
        candidate = f'{current} {word}'.strip()
        if current and draw.textlength(candidate, font=font) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate

    lines.append(current or '')
    line_height = font.size + line_gap if hasattr(font, 'size') else 18
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def _table_value(value):
    if value is None:
        return '-'
    if isinstance(value, float):
        return f'{value:.1f}'
    return str(value)


def _build_usage_report_pdf(user, report):
    """Draw a themed visual usage report as raster PDF pages."""
    width, height = 1240, 1754
    margin = 70
    content_bottom = height - 92
    colors = {
        'ink': '#2c211b',
        'muted': '#6f625b',
        'line': '#d8c5b3',
        'soft': '#fff8ea',
        'paper': '#fffdf6',
        'cream': '#f3dcc1',
        'clay_dark': '#71301f',
        'clay': '#a9492f',
        'green': '#527a3c',
        'red': '#a9492f',
        'gold': '#e7a931',
        'blue': '#2f6675',
        'orange': '#d86e50',
        'white': '#ffffff',
    }
    palette = [colors['green'], colors['clay'], colors['gold'], colors['blue'], colors['orange'], '#7a5b9a', '#4f8f8b']
    font_title = _load_pdf_font(42, bold=True)
    font_h1 = _load_pdf_font(30, bold=True)
    font_h2 = _load_pdf_font(22, bold=True)
    font_body = _load_pdf_font(20)
    font_small = _load_pdf_font(17)
    font_tiny = _load_pdf_font(15)
    font_mark = _load_pdf_font(30, bold=True)

    pages = []

    def new_page():
        image = Image.new('RGB', (width, height), colors['paper'])
        draw = ImageDraw.Draw(image)
        for x in range(0, width, 82):
            draw.line((x, 0, x, height), fill='#f2e8dc', width=1)
        for y in range(0, height, 82):
            draw.line((0, y, width, y), fill='#f2e8dc', width=1)
        draw.ellipse((width - 320, -210, width + 190, 310), fill='#f7e8d5')
        draw.ellipse((-190, height - 320, 260, height + 150), fill='#f0dfcd')
        return image, draw

    def finish_page(image, page_title):
        footer = ImageDraw.Draw(image)
        footer.line((margin, height - 58, width - margin, height - 58), fill=colors['line'], width=2)
        footer.text((margin, height - 40), 'EcoPlate AI', font=font_tiny, fill=colors['clay_dark'])
        footer.text((margin + 110, height - 40), page_title, font=font_tiny, fill=colors['muted'])
        page_number = len(pages) + 1
        footer.text((width - margin - 55, height - 40), f'Page {page_number}', font=font_tiny, fill=colors['muted'])
        pages.append(image)

    def draw_header(draw, title, subtitle):
        header = (margin, 46, width - margin, 206)
        draw.rounded_rectangle((header[0] + 8, header[1] + 10, header[2] + 8, header[3] + 10), radius=28, fill='#ead7c4')
        draw.rounded_rectangle(header, radius=28, fill=colors['clay_dark'])
        draw.ellipse((margin + 28, 82, margin + 96, 150), fill=colors['soft'], outline='#f5c985', width=4)
        draw.text((margin + 50, 98), 'E', font=font_mark, fill=colors['clay_dark'])
        draw.text((margin + 120, 80), title, font=font_title, fill=colors['white'])
        draw.text((margin + 124, 134), subtitle, font=font_body, fill='#f7dfbd')
        draw.text((width - margin - 270, 98), timezone.localdate().strftime('%B %d, %Y'), font=font_small, fill='#f7dfbd')

    def draw_panel(draw, box, title=None, accent=None):
        x1, y1, x2, y2 = box
        draw.rounded_rectangle((x1 + 8, y1 + 10, x2 + 8, y2 + 10), radius=24, fill='#ead7c4')
        draw.rounded_rectangle(box, radius=24, fill=colors['white'], outline=colors['line'], width=2)
        if accent:
            draw.rounded_rectangle((x1, y1, x2, y1 + 12), radius=24, fill=accent)
        if title:
            draw.text((x1 + 26, y1 + 26), title, font=font_h2, fill=colors['ink'])

    def draw_metric_card(draw, box, label, value, note, accent):
        draw_panel(draw, box, accent=accent)
        x1, y1, x2, _ = box
        draw.text((x1 + 26, y1 + 28), label, font=font_small, fill=colors['muted'])
        draw.text((x1 + 26, y1 + 62), value, font=font_h1, fill=colors['ink'])
        draw.text((x1 + 26, y1 + 104), note, font=font_tiny, fill=colors['muted'])

    def truncate_text(draw, text, font, max_width):
        text = _table_value(text)
        if draw.textlength(text, font=font) <= max_width:
            return text
        suffix = '...'
        while text and draw.textlength(text + suffix, font=font) > max_width:
            text = text[:-1]
        return text + suffix if text else suffix

    def status_color(value):
        status = str(value).lower()
        if 'active' in status or 'completed' in status or 'used' in status:
            return colors['green']
        if 'expired' in status or 'rejected' in status:
            return colors['clay']
        if 'pending' in status or 'expiring' in status:
            return colors['gold']
        if 'accepted' in status:
            return colors['blue']
        if 'donated' in status:
            return colors['orange']
        return colors['muted']

    def draw_status_badge(draw, box, text):
        fill = status_color(text)
        draw.rounded_rectangle(box, radius=14, fill=fill)
        label = truncate_text(draw, text, font_tiny, box[2] - box[0] - 16)
        draw.text((box[0] + 10, box[1] + 6), label, font=font_tiny, fill=colors['white'])

    def draw_pie_card(draw, box, labels, values, title):
        draw_panel(draw, box, title=title, accent=colors['clay'])
        x1, y1, x2, y2 = box
        total = sum(values)
        radius = min(168, (y2 - y1 - 140) // 2)
        center = (x1 + 210, y1 + 285)
        if not total:
            draw.ellipse((center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius), fill=colors['soft'], outline=colors['line'], width=2)
            draw.text((center[0] - 58, center[1] - 12), 'No data yet', font=font_body, fill=colors['muted'])
            return

        start = -90
        pie_box = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
        for index, value in enumerate(values):
            extent = (value / total) * 360
            draw.pieslice(pie_box, start=start, end=start + extent, fill=palette[index % len(palette)], outline=colors['white'], width=3)
            start += extent

        draw.ellipse((center[0] - 62, center[1] - 62, center[0] + 62, center[1] + 62), fill=colors['white'])
        draw.text((center[0] - 38, center[1] - 18), f'{total:.1f}', font=font_h2, fill=colors['ink'])
        draw.text((center[0] - 28, center[1] + 12), 'units', font=font_tiny, fill=colors['muted'])

        legend_x = x1 + 420
        legend_y = y1 + 96
        for index, (label, value) in enumerate(zip(labels[:8], values[:8])):
            y = legend_y + index * 44
            pct = (value / total) * 100 if total else 0
            draw.rounded_rectangle((legend_x, y + 5, legend_x + 24, y + 29), radius=6, fill=palette[index % len(palette)])
            label_text = truncate_text(draw, label, font_tiny, x2 - legend_x - 126)
            draw.text((legend_x + 36, y), label_text, font=font_tiny, fill=colors['ink'])
            draw.text((x2 - 88, y), f'{pct:.0f}%', font=font_tiny, fill=colors['muted'])

    def draw_bar_chart_card(draw, box, labels, values, title):
        draw_panel(draw, box, title=title, accent=colors['green'])
        x1, y1, x2, y2 = box
        if not values or max(values) <= 0:
            draw.text((x1 + 28, y1 + 102), 'No data yet', font=font_body, fill=colors['muted'])
            return

        max_value = max(values)
        available_width = x2 - x1 - 220
        bar_height = 34
        gap = 24
        for index, (label, value) in enumerate(zip(labels, values)):
            y = y1 + 96 + index * (bar_height + gap)
            if y + bar_height > y2 - 32:
                break
            draw.text((x1 + 26, y + 5), truncate_text(draw, label, font_tiny, 145), font=font_tiny, fill=colors['ink'])
            bar_width = int((value / max_value) * available_width)
            draw.rounded_rectangle((x1 + 170, y, x1 + 170 + bar_width, y + bar_height), radius=8, fill=palette[index % len(palette)])
            draw.text((x1 + 182 + bar_width, y + 5), f'{value:.1f}', font=font_tiny, fill=colors['muted'])

    def draw_table(draw, y, title, columns, rows, widths, max_rows):
        table_width = width - (2 * margin)
        panel_height = 108 + (max(1, min(len(rows), max_rows)) * 42)
        if len(rows) > max_rows:
            panel_height += 32
        panel_height = min(panel_height, content_bottom - y - 10)
        draw_panel(draw, (margin, y, width - margin, y + panel_height), title=title, accent=colors['blue'])
        y += 68
        x = margin
        row_height = 42
        header_height = 44
        draw.rectangle((margin + 18, y, width - margin - 18, y + header_height), fill=colors['clay_dark'])
        x = margin + 18
        for index, column in enumerate(columns):
            draw.text((x + 10, y + 11), column, font=font_small, fill=colors['white'])
            x += widths[index]
        y += header_height

        if not rows:
            draw.rectangle((margin + 18, y, width - margin - 18, y + row_height), fill=colors['soft'], outline=colors['line'])
            draw.text((margin + 32, y + 10), 'No data yet.', font=font_small, fill=colors['muted'])
            return y + row_height + 30

        for row in rows[:max_rows]:
            x = margin + 18
            fill = colors['white'] if (y // row_height) % 2 else '#fffaf0'
            draw.rectangle((margin + 18, y, width - margin - 18, y + row_height), fill=fill, outline=colors['line'])
            for index, cell in enumerate(row):
                text = _table_value(cell)
                max_cell_width = widths[index] - 20
                if columns[index].lower() == 'status':
                    draw_status_badge(draw, (x + 8, y + 7, x + min(widths[index] - 12, 132), y + 35), text)
                else:
                    draw.text((x + 10, y + 10), truncate_text(draw, text, font_tiny, max_cell_width), font=font_tiny, fill=colors['ink'])
                x += widths[index]
            y += row_height
        if len(rows) > max_rows:
            draw.text((margin + 22, y + 8), f'+ {len(rows) - max_rows} more rows available in the platform', font=font_tiny, fill=colors['muted'])
            y += 34
        return y + 34

    def draw_action_plan(draw, box):
        draw_panel(draw, box, title='AI Action Plan', accent=colors['gold'])
        x1, y1, x2, _ = box
        lines = [
            f'Donation impact: {report["saved_percent"]}% of donated plus at-risk food was donated.',
            'Move expired and expiring stock first; schedule NGO pickup before close of day.' if report['at_risk_total'] else 'Inventory is currently fresh; keep checking expiry before adding stock.',
            'Waste risk is higher than donations, so donate surplus earlier.' if report['wasted_total'] > report['donated_total'] else 'Donation flow is healthy; keep surplus moving to NGOs.',
        ]
        y = y1 + 86
        for index, line in enumerate(lines, start=1):
            draw.ellipse((x1 + 30, y + 6, x1 + 48, y + 24), fill=palette[index % len(palette)])
            y = _draw_wrapped_text(draw, (x1 + 62, y), line, font_small, colors['ink'], x2 - x1 - 92, line_gap=8)
            y += 16

    image, draw = new_page()
    draw_header(draw, 'Food Usage Report', f'{user.name or user.email} | {user.business_type or "Food business"}')

    metrics = [
        ('Used Food', f'{report["used_total"]:.1f}', 'units marked used', colors['green']),
        ('Donated Food', f'{report["donated_total"]:.1f}', 'units sent to NGOs', colors['gold']),
        ('Waste Risk', f'{report["wasted_total"]:.1f}', 'expired or expiring units', colors['clay']),
        ('Usable Inventory', f'{report["available_total"]:.1f}', 'active stock units', colors['blue']),
        ('At-risk Stock', f'{report["at_risk_total"]:.1f}', 'needs action soon', colors['orange']),
        ('Donation Impact', f'{report["saved_percent"]}%', 'donated vs risk', colors['green']),
    ]
    card_gap = 16
    card_width = (width - (2 * margin) - (2 * card_gap)) // 3
    card_height = 142
    y = 246
    for index, (label, value, note, accent) in enumerate(metrics):
        row = index // 3
        column = index % 3
        x = margin + column * (card_width + card_gap)
        yy = y + row * (card_height + card_gap)
        draw_metric_card(draw, (x, yy, x + card_width, yy + card_height), label, value, note, accent)

    insight_box = (margin, 566, width - margin, 724)
    draw_panel(draw, insight_box, title='Operational Snapshot', accent=colors['clay'])
    top_items = ', '.join([item.item_name for item in report['waste_items'][:3]]) or 'No expired or expiring food right now'
    snapshot = (
        f'Top priority: {top_items}. Keep donations and kitchen usage aligned with the expiry list. '
        f'The current platform data shows {report["handled_total"]:.1f} handled units across used, donated, and at-risk food.'
    )
    _draw_wrapped_text(draw, (margin + 28, 632), snapshot, font_body, colors['ink'], width - (2 * margin) - 56, line_gap=8)

    status_counts = list(report['inventory_items'].values('status').annotate(total=Sum('quantity')).order_by('status'))
    status_labels = [row['status'] for row in status_counts]
    status_values = [float(row['total'] or 0) for row in status_counts]
    draw_pie_card(draw, (margin, 780, margin + 540, 1322), report['chart_labels'], [float(v) for v in report['chart_values']], 'Expired and Expiring Food')
    draw_bar_chart_card(draw, (margin + 566, 780, width - margin, 1322), status_labels, status_values, 'Inventory Status')
    finish_page(image, 'Executive overview')

    image, draw = new_page()
    draw_header(draw, 'Waste and Donation Detail', 'Expired food, inventory risk, and NGO pickup movement')
    donation_counts = list(report['donations'].values('status').annotate(total=Sum('quantity')).order_by('status'))
    donation_labels = [row['status'] for row in donation_counts]
    donation_values = [float(row['total'] or 0) for row in donation_counts]
    draw_pie_card(draw, (margin, 246, margin + 540, 686), donation_labels, donation_values, 'Donation Status')
    draw_action_plan(draw, (margin + 566, 246, width - margin, 686))
    waste_rows = [(item.expiry_date, item.item_name, item.category, item.quantity, item.status) for item in report['waste_items']]
    y = draw_table(draw, 740, 'Expired / Expiring Food', ['Expiry', 'Item', 'Category', 'Qty', 'Status'], waste_rows, [190, 330, 230, 120, 230], 10)
    donation_rows = [
        (donation.pickup_date, donation.display_food_name, donation.quantity, donation.status, donation.ngo.name if donation.ngo else '-')
        for donation in report['donations']
    ]
    draw_table(draw, y + 8, 'Donations', ['Pickup', 'Item', 'Qty', 'Status', 'NGO'], donation_rows, [190, 330, 120, 180, 280], 4)
    finish_page(image, 'Waste and donation detail')

    image, draw = new_page()
    draw_header(draw, 'Inventory Register', 'Complete stock view with used food history')
    inventory_rows = [(item.item_name, item.category, item.quantity, item.expiry_date, item.status) for item in report['inventory_items']]
    y = draw_table(draw, 250, 'Inventory', ['Item', 'Category', 'Qty', 'Expiry', 'Status'], inventory_rows, [330, 230, 120, 190, 230], 18)

    used_rows = [(item.item_name, item.category, item.quantity) for item in report['used_items']]
    draw_table(draw, y + 10, 'Used Food', ['Item', 'Category', 'Qty'], used_rows, [470, 390, 240], 6)
    finish_page(image, 'Inventory register')

    output = BytesIO()
    first, rest = pages[0], pages[1:]
    first.save(output, format='PDF', save_all=True, append_images=rest, resolution=120.0)
    return output.getvalue()


def _usage_report_context(user):
    _refresh_inventory(InventoryItems.objects.filter(user=user))
    inventory_items = InventoryItems.objects.filter(user=user).order_by('category', 'item_name')
    donations = Donations.objects.filter(user=user).select_related('item', 'ngo').order_by('-pickup_date', '-id')
    waste_records = WasteRecords.objects.filter(user=user).select_related('item').order_by('-date', '-id')
    waste_items = _current_inventory_waste_items(user)
    chart_labels, chart_values = _current_inventory_waste_breakdown(user)
    used_items = inventory_items.filter(status='Used')

    used_total = used_items.aggregate(total=Sum('quantity'))['total'] or 0
    donated_total = donations.aggregate(total=Sum('quantity'))['total'] or 0
    wasted_total = sum(chart_values)
    available_total = inventory_items.filter(status__in=['Active', 'Expiring Soon']).aggregate(total=Sum('quantity'))['total'] or 0
    at_risk_total = inventory_items.filter(status__in=['Expired', 'Expiring Soon']).aggregate(total=Sum('quantity'))['total'] or 0
    handled_total = used_total + donated_total + wasted_total
    saved_percent = round((donated_total / (donated_total + wasted_total)) * 100, 1) if donated_total + wasted_total else 0

    return {
        'inventory_items': inventory_items,
        'donations': donations,
        'waste_records': waste_records,
        'waste_items': waste_items,
        'used_items': used_items,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
        'used_total': used_total,
        'donated_total': donated_total,
        'wasted_total': wasted_total,
        'available_total': available_total,
        'at_risk_total': at_risk_total,
        'handled_total': handled_total,
        'saved_percent': saved_percent,
    }


def _usage_report_lines(user, report):
    today = timezone.localdate()
    lines = [
        f'AI Usage Report for {user.name or user.email}',
        f'Business type: {user.business_type or "Food business"}',
        f'Generated on: {today.strftime("%B %d, %Y")}',
        '',
        'Summary',
        f'- Food used: {report["used_total"]:.1f} units',
        f'- Food wasted: {report["wasted_total"]:.1f} units',
        f'- Food donated: {report["donated_total"]:.1f} units',
        f'- Current usable inventory: {report["available_total"]:.1f} units',
        f'- Current at-risk inventory: {report["at_risk_total"]:.1f} units',
        f'- Donation impact versus waste: {report["saved_percent"]}% of donated+wasted food was donated',
        '',
        'Waste Breakdown Pie Chart Data',
    ]

    if report['waste_items']:
        for item in report['waste_items'][:24]:
            lines.append(
                f'- {item.item_name}: {item.quantity:.1f} units, {item.status}, expires {item.expiry_date}'
            )
    else:
        lines.append('- No current inventory is expired or expiring soon, so the pie chart has no active waste-risk slices.')

    lines.extend([
        '',
        'AI Recommendations',
    ])

    if report['at_risk_total']:
        lines.append('- Prioritize expiring items today and move surplus to donation before the pickup window closes.')
    else:
        lines.append('- Current inventory is fresh. Keep checking expiry dates before adding new stock.')

    if report['wasted_total'] > report['donated_total']:
        lines.append('- Waste is higher than donations. Schedule earlier NGO pickups for items that will expire within 1-2 days.')
    elif report['donated_total']:
        lines.append('- Donation performance is healthy. Continue converting surplus stock into scheduled donations.')
    else:
        lines.append('- No donation quantity is recorded yet. Use donations for excess fresh food before it becomes waste.')

    lines.extend([
        '- Track prepared foods separately from dry stock because cooked items expire much faster.',
        '',
        'Previous Donation Data',
    ])

    if report['donations']:
        for donation in report['donations'][:18]:
            receiver = donation.ngo.name if donation.ngo and donation.ngo.name else donation.ngo.email if donation.ngo else 'Waiting for NGO'
            lines.append(
                f'- {donation.pickup_date}: {donation.display_food_name} ({donation.quantity:.1f} units) to {receiver} - {donation.status}'
            )
    else:
        lines.append('- No donation records found.')

    lines.extend(['', 'Waste History Data'])
    if report['waste_records']:
        for record in report['waste_records'][:18]:
            lines.append(f'- {record.date}: {record.item.item_name} wasted {record.quantity_wasted:.1f} units')
    else:
        lines.append('- No waste records found.')

    lines.extend(['', 'Used Inventory Items'])
    if report['used_items']:
        for item in report['used_items'][:18]:
            lines.append(f'- {item.item_name}: {item.quantity:.1f} units used')
    else:
        lines.append('- No items are currently marked as used.')

    return lines


def home(request):
    return render(request, 'core/home.html')


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Welcome to EcoPlate AI.')
        return redirect('dashboard')
    return render(request, 'core/auth.html', {'form': form, 'mode': 'signup'})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    error = None
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user:
            login(request, user)
            if user.role == 'Admin':
                return redirect('admin_portal')
            if user.role == 'NGO':
                return redirect('ngo_donations')
            return redirect('dashboard')
        error = 'Invalid email or password.'
    return render(request, 'core/auth.html', {'mode': 'login', 'error': error})


def ngo_signup_view(request):
    if request.user.is_authenticated:
        return redirect('ngo_donations' if request.user.role == 'NGO' else 'dashboard')
    form = NGOSignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Welcome. You can now receive available food donations.')
        return redirect('ngo_donations')
    return render(request, 'core/auth.html', {'form': form, 'mode': 'ngo_signup'})


def ngo_login_view(request):
    if request.user.is_authenticated:
        return redirect('ngo_donations' if request.user.role == 'NGO' else 'dashboard')
    error = None
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user and user.role == 'NGO':
            login(request, user)
            return redirect('ngo_donations')
        error = 'Invalid NGO email or password.'
    return render(request, 'core/auth.html', {'mode': 'ngo_login', 'error': error})


def forgot_password_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    next_login = request.GET.get('next', 'login')
    login_url_name = 'ngo_login' if next_login == 'ngo' else 'login'
    reset_data = request.session.get('password_reset_otp')
    reset_user = None
    otp_verified = bool(reset_data and reset_data.get('otp_verified'))
    verify_form = None
    otp_form = None

    if reset_data:
        expires_at = datetime.fromisoformat(reset_data['expires_at'])
        if expires_at <= timezone.now():
            request.session.pop('password_reset_otp', None)
            messages.error(request, 'OTP expired. Please request a new OTP.')
            reset_data = None
        else:
            reset_user = User.objects.filter(id=reset_data['user_id'], is_active=True).first()
            if not reset_user:
                request.session.pop('password_reset_otp', None)
                reset_data = None

    if request.method == 'POST' and 'send_otp' in request.POST:
        email_form = ForgotPasswordEmailForm(request.POST)
        otp_user = reset_user
        if otp_user or email_form.is_valid():
            otp_user = otp_user or email_form.user
            otp = f'{random.randint(100000, 999999)}'
            request.session['password_reset_otp'] = {
                'user_id': otp_user.id,
                'email': otp_user.email,
                'otp': otp,
                'expires_at': (timezone.now() + timedelta(minutes=10)).isoformat(),
                'next_login': next_login,
                'otp_verified': False,
            }
            try:
                send_mail(
                    'EcoPlate AI password reset OTP',
                    f'Your EcoPlate AI password reset OTP is {otp}. It is valid for 10 minutes. You can open this email on your mobile to confirm the reset.',
                    None,
                    [otp_user.email],
                    fail_silently=False,
                )
                messages.success(request, 'OTP sent to your registered email address. Open Gmail on your mobile to view it.')
            except Exception as e:
                print(f'\n--- FALLBACK OTP ---\nEmail: {otp_user.email}\nOTP: {otp}\n--------------------\n')
                messages.warning(request, 'SMTP error. OTP printed to server console for testing.')

            return redirect(f'{request.path}?next={next_login}')
    else:
        email_form = ForgotPasswordEmailForm()

    if reset_user:
        if not otp_verified and request.method == 'POST' and 'verify_otp' in request.POST:
            verify_form = OTPVerifyForm(request.POST)
            if verify_form.is_valid():
                entered_otp = verify_form.cleaned_data['otp'].strip()
                if entered_otp != reset_data['otp']:
                    verify_form.add_error('otp', 'Invalid OTP.')
                else:
                    reset_data['otp_verified'] = True
                    request.session['password_reset_otp'] = reset_data
                    messages.success(request, 'OTP verified. You can now set a new password.')
                    return redirect(f'{request.path}?next={reset_data.get("next_login", next_login)}')
        elif otp_verified and request.method == 'POST' and 'reset_password' in request.POST:
            otp_form = OTPPasswordResetForm(reset_user, request.POST)
            if otp_form.is_valid():
                user = otp_form.save()
                request.session.pop('password_reset_otp', None)
                messages.success(request, 'Password reset successfully. Please login with your new password.')
                if user.role == 'NGO':
                    return redirect('ngo_login')
                return redirect('login')

        if otp_verified and not otp_form:
            otp_form = OTPPasswordResetForm(reset_user)
        elif not verify_form:
            verify_form = OTPVerifyForm()

    return render(request, 'core/auth.html', {
        'form': email_form,
        'verify_form': verify_form,
        'otp_form': otp_form,
        'mode': 'forgot_password',
        'login_url_name': login_url_name,
        'reset_email': reset_data['email'] if reset_data else '',
        'otp_verified': otp_verified,
    })


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    if request.user.role == 'Admin':
        return redirect('admin_portal')
    if request.user.role == 'NGO':
        return redirect('ngo_donations')
    _refresh_inventory(InventoryItems.objects.filter(user=request.user))
    _create_waste_records(request.user)
    items = InventoryItems.objects.filter(user=request.user)
    inventory_stats = items.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(status='Active')),
        expiring=Count('id', filter=Q(status='Expiring Soon')),
        expired=Count('id', filter=Q(status='Expired')),
        used=Count('id', filter=Q(status='Used')),
        donated=Count('id', filter=Q(status='Donated')),
    )
    waste_total = WasteRecords.objects.filter(user=request.user).aggregate(total=Sum('quantity_wasted'))['total'] or 0
    donated_total = Donations.objects.filter(user=request.user).aggregate(total=Sum('quantity'))['total'] or 0
    waste_reduced = round((donated_total / (donated_total + waste_total)) * 100, 1) if donated_total + waste_total else 0
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    daily_waste = dict(
        WasteRecords.objects.filter(user=request.user, date__range=(week_start, today))
        .values('date')
        .annotate(total=Sum('quantity_wasted'))
        .values_list('date', 'total')
    )
    week_days = [week_start + timedelta(days=offset) for offset in range(7)]
    context = {
        'total_inventory': inventory_stats['total'],
        'active_items': inventory_stats['active'],
        'expiring_items': inventory_stats['expiring'],
        'expired_items': inventory_stats['expired'],
        'used_items': inventory_stats['used'],
        'donated_items': inventory_stats['donated'],
        'waste_reduced': waste_reduced,
        'week_labels': [day.strftime('%a') for day in week_days],
        'week_values': [float(daily_waste.get(day, 0) or 0) for day in week_days],
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def inventory(request):
    form = InventoryItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item, created = _save_or_update_inventory_item(form, request.user)
        message = 'Inventory item added.' if created else f'{item.item_name} inventory updated.'
        messages.success(request, message)
        return redirect('inventory')
    _refresh_inventory(InventoryItems.objects.filter(user=request.user))
    items = InventoryItems.objects.filter(user=request.user)
    status_filter = request.GET.get('status', '').strip()
    if status_filter in ['Active', 'Expiring Soon', 'Expired']:
        items = items.filter(status=status_filter)
    donated_items = Donations.objects.filter(user=request.user).select_related('item', 'ngo').order_by('-pickup_date', '-id')
    return render(request, 'core/inventory.html', {
        'form': form,
        'items': items,
        'status_filter': status_filter,
        'donated_items': donated_items,
    })


@login_required
def alerts(request):
    _refresh_inventory(InventoryItems.objects.filter(user=request.user))
    items = InventoryItems.objects.filter(user=request.user, status__in=['Expiring Soon', 'Expired'])
    return render(request, 'core/alerts.html', {'items': items})


@login_required
def mark_used(request, item_id):
    item = get_object_or_404(InventoryItems, id=item_id, user=request.user)
    if request.method == 'POST':
        item.refresh_status()
        if item.status == 'Expired':
            messages.error(request, f'{item.item_name} has expired and cannot be marked as used.')
            return redirect('alerts')
        item.status = 'Used'
        item.save(update_fields=['status'])
        messages.success(request, f'{item.item_name} marked as used.')
    return redirect('alerts')


@login_required
def prediction(request):
    form = PredictionForm(request.POST or None, user=request.user)
    result = None
    ai_output = None
    target_date = timezone.localdate()
    
    if request.method == 'POST' and form.is_valid():
        item = form.cleaned_data['item']
        target_date = form.cleaned_data['date']
        ai_output = EcoWasteAI(request.user).predict_inventory_need(item, target_date)
        result = Predictions.objects.create(
            user=request.user,
            item=item,
            predicted_waste=ai_output['predicted_waste'],
            suggestion=ai_output['suggestion'],
            date=target_date,
        )
        messages.success(request, f"Prediction generated using {ai_output['engine']}.")
    
    ai = EcoWasteAI(request.user)
    inventory_items = InventoryItems.objects.filter(
        user=request.user,
        status__in=['Active', 'Expiring Soon'],
    ).order_by('category', 'expiry_date', 'item_name')
    preparation_rows = []
    total_available = 0
    total_predicted_waste = 0
    total_to_prepare = 0

    for item in inventory_items:
        prediction_data = ai.predict_inventory_need(item, target_date)
        inventory_needed = prediction_data['inventory_needed']
        extra_required = prediction_data['extra_required']
        total_available += item.quantity
        total_predicted_waste += extra_required
        total_to_prepare += inventory_needed

        demand_percent = (inventory_needed / item.quantity) * 100 if item.quantity else 0
        if prediction_data['demand_level'] == 'Rush':
            action = 'Rush day: stock more inventory'
        elif extra_required:
            action = 'Add extra stock if needed'
        else:
            action = 'Normal day: keep inventory lighter'

        preparation_rows.append({
            'item': item,
            'predicted_waste': round(extra_required, 1),
            'prepare_quantity': round(inventory_needed, 1),
            'waste_percent': round(demand_percent, 1),
            'confidence': prediction_data['confidence'],
            'demand_level': prediction_data['demand_level'],
            'demand_factor': prediction_data['demand_factor'],
            'action': action,
        })

    predictions = Predictions.objects.filter(user=request.user).select_related('item')[:5]
    
    context = {
        'form': form,
        'result': result,
        'ai_output': ai_output,
        'target_date': target_date,
        'preparation_rows': preparation_rows,
        'total_available': round(total_available, 1),
        'total_predicted_waste': round(total_predicted_waste, 1),
        'total_to_prepare': round(total_to_prepare, 1),
        'predictions': predictions,
    }
    
    return render(request, 'core/prediction.html', context)


@login_required
def waste_tracking(request):
    _refresh_inventory(InventoryItems.objects.filter(user=request.user))
    _create_waste_records(request.user)
    waste_items = _current_inventory_waste_items(request.user)
    chart_labels, chart_values = _current_inventory_waste_breakdown(request.user)
    return render(request, 'core/waste.html', {
        'waste_items': waste_items,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    })


@login_required
def donations(request):
    if request.user.role == 'NGO':
        return redirect('ngo_donations')
    initial = {}
    if request.GET.get('item'):
        item = InventoryItems.objects.filter(id=request.GET['item'], user=request.user).first()
        if item:
            initial.update({
                'item': item.id,
                'quantity': item.quantity,
            })
    form = DonationForm(request.POST or None, user=request.user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        donation = form.save(commit=False)
        donation.user = request.user
        donation.status = Donations.STATUS_PENDING_ADMIN
        
        if donation.item:
            donation.food_name = donation.item.item_name
            donation.food_type = donation.item.category
            donation.expiry_time = _inventory_expiry_time(donation.item)
            donation.pickup_date = donation.item.expiry_date
        else:
            donation.pickup_date = timezone.localdate()

        donation.pickup_location = request.POST.get('pickup_location', donation.pickup_location).strip()
        donation.contact_details = request.POST.get('contact_details', donation.contact_details).strip()
        if request.POST.get('food_name') and not donation.food_name:
            donation.food_name = request.POST['food_name'].strip()
        if request.POST.get('food_type') and not donation.food_type:
            donation.food_type = request.POST['food_type'].strip()
        if request.POST.get('expiry_time') and not donation.expiry_time:
            try:
                donation.expiry_time = timezone.make_aware(
                    datetime.fromisoformat(request.POST['expiry_time'])
                )
            except ValueError:
                pass
            
        donation.save()
        item = donation.item
        if item:
            item.quantity = max(item.quantity - donation.quantity, 0)
            if item.quantity == 0:
                item.status = 'Donated'
            item.save(update_fields=['quantity', 'status'])
        _create_notification(
            f'New donation from {request.user.name or request.user.email} is pending admin approval.',
            donation=donation,
            target_role='Admin',
        )
        messages.success(request, 'Donation submitted and waiting for admin approval.')
        return redirect('donations')
    donation_list = Donations.objects.filter(user=request.user).select_related('item', 'ngo').order_by('-pickup_date', '-id')
    return render(request, 'core/donations.html', {
        'form': form,
        'donations': donation_list,
    })


@login_required
def usage_report(request):
    if request.user.role != 'User':
        return HttpResponseForbidden('Only hotel and restaurant accounts can view usage reports.')

    report = _usage_report_context(request.user)
    return render(request, 'core/usage_report.html', report)


@login_required
def usage_report_pdf(request):
    if request.user.role != 'User':
        return HttpResponseForbidden('Only hotel and restaurant accounts can generate usage reports.')

    report = _usage_report_context(request.user)
    pdf = _build_usage_report_pdf(request.user, report)
    filename = f'ecoplate-usage-report-{timezone.localdate().isoformat()}.pdf'
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def complete_donation(request, donation_id):
    if not _require_ngo(request.user):
        return HttpResponseForbidden('This action is only for NGO accounts.')
    donation = get_object_or_404(Donations, id=donation_id, ngo=request.user, status=Donations.STATUS_ACCEPTED_NGO)
    if request.method == 'POST':
        donation.status = Donations.STATUS_COMPLETED
        donation.received_at = timezone.now()
        donation.save(update_fields=['status', 'received_at'])
        messages.success(request, f'{donation.display_food_name} marked as completed and received.')
    return redirect('ngo_donations')


def _require_ngo(user):
    return user.is_authenticated and user.role == 'NGO'


def _require_admin(user):
    return user.is_authenticated and user.role == 'Admin'


def _food_business_accounts():
    return User.objects.filter(
        role='User',
        business_type__in=['Hotel', 'Restaurant'],
    ).order_by('business_type', 'name', 'email')


@login_required
def admin_portal(request):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This page is only for admin accounts.')

    food_business_types = ['Hotel', 'Restaurant']
    registered_accounts = User.objects.exclude(role='Admin').order_by('business_type', 'name', 'email')
    food_accounts = registered_accounts.filter(business_type__in=food_business_types)
    ngo_accounts = registered_accounts.filter(Q(role='NGO') | Q(business_type='NGO'))
    hotel_accounts = registered_accounts.filter(role='User', business_type='Hotel')
    restaurant_accounts = registered_accounts.filter(role='User', business_type='Restaurant')
    pending_admin_donations = Donations.objects.filter(
        status=Donations.STATUS_PENDING_ADMIN,
    ).select_related('user', 'ngo', 'item').order_by('-donated_at', '-id')
    donation_list = Donations.objects.select_related('user', 'ngo', 'item').order_by('-donated_at', '-pickup_date', '-id')[:25]

    production_workflow = []
    for account in food_accounts[:10]:
        demand_ai = FoodDemandAI(account)
        today_prediction = demand_ai.predict_daily_demand(timezone.localdate())
        week_prediction = [
            demand_ai.predict_daily_demand(timezone.localdate() + timedelta(days=offset))
            for offset in range(7)
        ]
        total_week_demand = sum(day['predicted_demand'] for day in week_prediction)
        upcoming_events = LocalEvent.objects.filter(
            user=account,
            is_active=True,
            event_date__gte=timezone.localdate()
        ).order_by('event_date')[:3]
        inventory_total = InventoryItems.objects.filter(
            user=account,
            status__in=['Active', 'Expiring Soon']
        ).aggregate(total=Sum('quantity'))['total'] or 0
        production_workflow.append({
            'account': account,
            'today_prediction': today_prediction,
            'weekly_demand': round(total_week_demand, 1),
            'inventory_total': round(inventory_total, 1),
            'upcoming_events': upcoming_events,
            'recommendation': _production_recommendation(total_week_demand, inventory_total),
        })

    stats = {
        'registered_accounts': registered_accounts.count(),
        'food_accounts': food_accounts.count(),
        'hotel_accounts': hotel_accounts.count(),
        'restaurant_accounts': restaurant_accounts.count(),
        'ngo_accounts': ngo_accounts.count(),
        'active_accounts': registered_accounts.filter(is_active=True).count(),
        'inactive_accounts': registered_accounts.filter(is_active=False).count(),
        'inventory_items': InventoryItems.objects.filter(user__in=food_accounts).count(),
        'pending_donations': pending_admin_donations.count(),
        'approved_donations': Donations.objects.filter(status=Donations.STATUS_APPROVED).count(),
        'accepted_donations': Donations.objects.filter(status=Donations.STATUS_ACCEPTED_NGO).count(),
        'received_donations': Donations.objects.filter(status=Donations.STATUS_COMPLETED).count(),
    }

    return render(request, 'core/admin_portal.html', {
        'registered_accounts': registered_accounts,
        'food_accounts': food_accounts,
        'ngo_accounts': ngo_accounts,
        'pending_admin_donations': pending_admin_donations,
        'donations': donation_list,
        'production_workflow': production_workflow,
        'stats': stats,
    })


@login_required
def admin_approve_donation(request, donation_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')
    donation = get_object_or_404(Donations, id=donation_id, status=Donations.STATUS_PENDING_ADMIN)
    if request.method == 'POST':
        donation.status = Donations.STATUS_APPROVED
        donation.admin_reviewer = request.user
        donation.approved_at = timezone.now()
        donation.rejected_at = None
        donation.save(update_fields=['status', 'admin_reviewer', 'approved_at', 'rejected_at'])
        _create_notification(
            f'Your donation "{donation.display_food_name}" was approved by admin and is now visible to NGOs.',
            donation=donation,
            user=donation.user,
        )
        _create_notification(
            f'Approved donation available: {donation.display_food_name} from {donation.user.name or donation.user.email}.',
            donation=donation,
            target_role='NGO',
        )
        messages.success(request, f'{donation.display_food_name} approved for NGO pickup.')
    return redirect('admin_portal')


@login_required
def admin_reject_donation(request, donation_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')
    donation = get_object_or_404(Donations, id=donation_id, status=Donations.STATUS_PENDING_ADMIN)
    if request.method == 'POST':
        donation.status = Donations.STATUS_REJECTED_ADMIN
        donation.admin_reviewer = request.user
        donation.rejected_at = timezone.now()
        donation.save(update_fields=['status', 'admin_reviewer', 'rejected_at'])
        _restore_donation_inventory(donation)
        _create_notification(
            f'Your donation "{donation.display_food_name}" was rejected by admin.',
            donation=donation,
            user=donation.user,
        )
        messages.success(request, f'{donation.display_food_name} rejected.')
    return redirect('admin_portal')


@login_required
def admin_inventory(request):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This page is only for admin accounts.')

    food_accounts = list(_food_business_accounts())
    form = AdminInventoryItemForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        account = form.cleaned_data['user']
        item, created = _save_or_update_inventory_item(form, account)
        action = 'added to' if created else 'updated for'
        messages.success(request, f'{item.item_name} {action} {item.user.name or item.user.email}.')
        return redirect('admin_inventory')

    all_food_items = InventoryItems.objects.filter(user__in=food_accounts)
    _refresh_inventory(all_food_items)

    items = all_food_items.select_related('user')
    account_id = request.GET.get('account')
    status = request.GET.get('status')
    business_type = request.GET.get('type')
    category = request.GET.get('category')

    if account_id:
        items = items.filter(user_id=account_id)
    if status:
        items = items.filter(status=status)
    if business_type in ['Hotel', 'Restaurant']:
        items = items.filter(user__business_type=business_type)
    if category:
        items = items.filter(category=category)

    account_summaries = {
        row['user_id']: row
        for row in all_food_items.values('user_id').annotate(
            item_count=Count('id'),
            active_quantity=Sum('quantity', filter=Q(status__in=['Active', 'Expiring Soon'])),
        )
    }
    category_breakdowns = {}
    for row in all_food_items.filter(status__in=['Active', 'Expiring Soon']).values(
        'user_id', 'category'
    ).annotate(total=Sum('quantity'), count=Count('id')).order_by('category'):
        category_breakdowns.setdefault(row['user_id'], []).append(row)

    priority_items = {}
    priority_queryset = InventoryItems.objects.filter(
        user__in=food_accounts,
        status__in=['Active', 'Expiring Soon'],
    ).annotate(
        priority_rank=Window(
            expression=RowNumber(),
            partition_by=[F('user_id')],
            order_by=[F('expiry_date').asc(), F('category').asc(), F('item_name').asc(), F('id').asc()],
        )
    ).filter(priority_rank__lte=4).order_by('user_id', 'priority_rank')
    for item in priority_queryset:
        priority_items.setdefault(item.user_id, []).append(item)

    inventory_summary = all_food_items.aggregate(
        total_items=Count('id'),
        total_quantity=Sum('quantity'),
        active_items=Count('id', filter=Q(status='Active')),
        expiring_items=Count('id', filter=Q(status='Expiring Soon')),
        expired_items=Count('id', filter=Q(status='Expired')),
    )
    account_inventory = []
    for account in food_accounts:
        summary = account_summaries.get(account.id, {})
        daily_prediction = FoodDemandAI(account).predict_daily_demand(timezone.localdate())
        account_inventory.append({
            'account': account,
            'item_count': summary.get('item_count', 0),
            'active_quantity': round(summary.get('active_quantity') or 0, 1),
            'category_breakdown': category_breakdowns.get(account.id, []),
            'priority_items': priority_items.get(account.id, []),
            'daily_prediction': daily_prediction,
        })

    stats = {
        'total_items': inventory_summary['total_items'],
        'total_quantity': round(inventory_summary['total_quantity'] or 0, 1),
        'active_items': inventory_summary['active_items'],
        'expiring_items': inventory_summary['expiring_items'],
        'expired_items': inventory_summary['expired_items'],
    }

    return render(request, 'core/admin_inventory.html', {
        'form': form,
        'items': items,
        'food_accounts': food_accounts,
        'stats': stats,
        'selected_account': account_id or '',
        'selected_status': status or '',
        'selected_type': business_type or '',
        'selected_category': category or '',
        'status_choices': InventoryItems.STATUS_CHOICES,
        'category_choices': InventoryItems.CATEGORY_CHOICES,
        'account_inventory': account_inventory,
    })


@login_required
def admin_inventory_status(request, item_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')

    item = get_object_or_404(
        InventoryItems,
        id=item_id,
        user__role='User',
        user__business_type__in=['Hotel', 'Restaurant'],
    )

    if request.method == 'POST':
        status = request.POST.get('status')
        if status in dict(InventoryItems.STATUS_CHOICES):
            item.status = status
            if status in ['Used', 'Donated']:
                item.quantity = 0
                item.save(update_fields=['status', 'quantity'])
            elif status == 'Active':
                item.refresh_status(save=False)
                item.save(update_fields=['status'])
            else:
                item.save(update_fields=['status'])
            messages.success(request, f'{item.item_name} updated to {item.status}.')
        else:
            messages.error(request, 'Invalid inventory status.')

    return redirect('admin_inventory')


@login_required
def admin_inventory_donate(request, item_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')

    item = get_object_or_404(
        InventoryItems,
        id=item_id,
        user__role='User',
        user__business_type__in=['Hotel', 'Restaurant'],
    )

    if request.method == 'POST':
        quantity = item.quantity
        if quantity <= 0:
            messages.error(request, 'This item has no quantity available to donate.')
            return redirect('admin_inventory')

        Donations.objects.create(
            user=item.user,
            item=item,
            food_name=item.item_name,
            food_type=item.category,
            quantity=quantity,
            status=Donations.STATUS_APPROVED,
            expiry_time=_inventory_expiry_time(item),
            pickup_location=item.user.location or '',
            contact_details=item.user.email,
            pickup_date=timezone.localdate(),
            approved_at=timezone.now(),
            admin_reviewer=request.user,
        )
        item.quantity = 0
        item.status = 'Donated'
        item.save(update_fields=['quantity', 'status'])
        messages.success(request, f'{item.item_name} scheduled for donation from {item.user.name or item.user.email}.')

    return redirect('admin_inventory')


@login_required
def admin_inventory_delete(request, item_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')

    item = get_object_or_404(
        InventoryItems,
        id=item_id,
        user__role='User',
        user__business_type__in=['Hotel', 'Restaurant'],
    )

    if request.method == 'POST':
        item_name = item.item_name
        account_name = item.user.name or item.user.email
        item.delete()
        messages.success(request, f'{item_name} removed from {account_name}.')

    return redirect('admin_inventory')


def _production_recommendation(weekly_demand, inventory_total):
    if weekly_demand <= 0:
        return 'Add events or inventory history to improve production planning.'
    if inventory_total >= weekly_demand:
        return 'Current stock can support the forecast. Prepare against predicted demand and monitor expiry.'
    shortage = round(weekly_demand - inventory_total, 1)
    return f'Forecast is higher than current stock by {shortage} units. Plan procurement before preparation.'


@login_required
def toggle_account_status(request, user_id):
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')
    account = get_object_or_404(User, id=user_id)
    if account.role == 'Admin':
        messages.error(request, 'Admin accounts cannot be changed from this portal.')
        return redirect('admin_portal')
    if request.method == 'POST':
        account.is_active = not account.is_active
        account.save(update_fields=['is_active'])
        state = 'activated' if account.is_active else 'deactivated'
        messages.success(request, f'{account.name or account.email} has been {state}.')
    return redirect('admin_portal')


def delete_account(request, user_id):
    """Permanently delete a user account and all associated data"""
    if not _require_admin(request.user):
        return HttpResponseForbidden('This action is only for admin accounts.')
    
    account = get_object_or_404(User, id=user_id)
    
    # Prevent deletion of admin accounts
    if account.role == 'Admin':
        messages.error(request, 'Admin accounts cannot be deleted from this portal.')
        return redirect('admin_portal')
    
    if request.method == 'POST':
        account_name = account.name or account.email
        account_role = account.role
        account.delete()
        messages.success(request, f'Account "{account_name}" ({account_role}) and all associated data have been permanently deleted.')
        return redirect('admin_portal')
    
    # Show confirmation page
    return render(request, 'core/confirm_delete_account.html', {'account': account})


@login_required
def ngo_donations(request):
    if not _require_ngo(request.user):
        return HttpResponseForbidden('This page is only for NGO accounts.')
    available_donations = Donations.objects.filter(
        Q(ngo__isnull=True) | Q(ngo=request.user),
        status__in=[Donations.STATUS_APPROVED, Donations.STATUS_REJECTED_NGO],
    ).exclude(
        ngo_responses__ngo=request.user,
        ngo_responses__response=NGOResponse.RESPONSE_REJECTED,
    ).select_related('item', 'user', 'ngo').distinct()
    accepted_donations = Donations.objects.filter(
        ngo=request.user,
        status__in=[Donations.STATUS_ACCEPTED_NGO, Donations.STATUS_COMPLETED],
    ).select_related('item', 'user')
    stats = {
        'available': available_donations.count(),
        'accepted': accepted_donations.filter(status=Donations.STATUS_ACCEPTED_NGO).count(),
        'received': accepted_donations.filter(status=Donations.STATUS_COMPLETED).count(),
    }
    return render(request, 'core/ngo_donations.html', {
        'available_donations': available_donations,
        'accepted_donations': accepted_donations,
        'stats': stats,
    })


@login_required
def accept_donation(request, donation_id):
    if not _require_ngo(request.user):
        return HttpResponseForbidden('This action is only for NGO accounts.')
    donation = get_object_or_404(
        Donations.objects.filter(
            Q(ngo__isnull=True) | Q(ngo=request.user),
            status__in=[Donations.STATUS_APPROVED, Donations.STATUS_REJECTED_NGO],
        ).exclude(
            ngo_responses__ngo=request.user,
            ngo_responses__response=NGOResponse.RESPONSE_REJECTED,
        ),
        id=donation_id,
    )
    if request.method == 'POST':
        donation.ngo = request.user
        donation.status = Donations.STATUS_ACCEPTED_NGO
        donation.accepted_at = timezone.now()
        donation.save(update_fields=['ngo', 'status', 'accepted_at'])
        NGOResponse.objects.update_or_create(
            donation=donation,
            ngo=request.user,
            defaults={'response': NGOResponse.RESPONSE_ACCEPTED, 'responded_at': timezone.now()},
        )
        _create_notification(
            f'{request.user.name or request.user.email} accepted donation "{donation.display_food_name}".',
            donation=donation,
            user=donation.user,
        )
        _create_notification(
            f'{request.user.name or request.user.email} accepted donation "{donation.display_food_name}".',
            donation=donation,
            target_role='Admin',
        )
        messages.success(request, f'{donation.display_food_name} donation accepted.')
    return redirect('ngo_donations')


@login_required
def receive_donation(request, donation_id):
    if not _require_ngo(request.user):
        return HttpResponseForbidden('This action is only for NGO accounts.')
    donation = get_object_or_404(Donations, id=donation_id, ngo=request.user, status=Donations.STATUS_ACCEPTED_NGO)
    if request.method == 'POST':
        donation.status = Donations.STATUS_COMPLETED
        donation.received_at = timezone.now()
        donation.save(update_fields=['status', 'received_at'])
        _create_notification(
            f'{request.user.name or request.user.email} marked donation "{donation.display_food_name}" as received.',
            donation=donation,
            user=donation.user,
        )
        _create_notification(
            f'{request.user.name or request.user.email} marked donation "{donation.display_food_name}" as received.',
            donation=donation,
            target_role='Admin',
        )
        messages.success(request, f'{donation.display_food_name} marked as received.')
    return redirect('ngo_donations')


@login_required
def reject_donation(request, donation_id):
    if not _require_ngo(request.user):
        return HttpResponseForbidden('This action is only for NGO accounts.')
    donation = get_object_or_404(
        Donations.objects.filter(
            Q(ngo__isnull=True) | Q(ngo=request.user),
            status__in=[Donations.STATUS_APPROVED, Donations.STATUS_REJECTED_NGO],
        ).exclude(
            ngo_responses__ngo=request.user,
            ngo_responses__response=NGOResponse.RESPONSE_REJECTED,
        ),
        id=donation_id,
    )
    if request.method == 'POST':
        donation.status = Donations.STATUS_REJECTED_NGO
        donation.save(update_fields=['status'])
        
        # Return food to the donor's inventory
        _restore_donation_inventory(donation)
        
        NGOResponse.objects.update_or_create(
            donation=donation,
            ngo=request.user,
            defaults={'response': NGOResponse.RESPONSE_REJECTED, 'responded_at': timezone.now()},
        )
        _create_notification(
            f'{request.user.name or request.user.email} rejected donation "{donation.display_food_name}". The food has been returned to the donor\'s inventory.',
            donation=donation,
            target_role='Admin',
        )
        messages.success(request, f'{donation.display_food_name} rejected. The food has been returned to the donor.')
    return redirect('ngo_donations')


@login_required
def profile(request):
    profile_form = ProfileForm(request.POST or None, instance=request.user, prefix='profile')
    password_form = UserPasswordChangeForm(request.user, request.POST or None, prefix='password')
    if request.method == 'POST':
        if 'save_profile' in request.POST and profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Profile updated.')
            return redirect('profile')
        if 'change_password' in request.POST and password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed.')
            return redirect('profile')
    return render(request, 'core/profile.html', {
        'profile_form': profile_form,
        'password_form': password_form,
    })


# ===== FOOD DEMAND PREDICTION VIEWS =====

@login_required
def events(request):
    """View and manage local events"""
    form = LocalEventForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        event = form.save(commit=False)
        event.user = request.user
        event.save()
        messages.success(request, f'Event "{event.event_name}" created successfully.')
        return redirect('events')
    
    events_list = LocalEvent.objects.filter(user=request.user, is_active=True).order_by('event_date')
    past_events = LocalEvent.objects.filter(user=request.user, is_active=False).order_by('-event_date')[:5]
    
    return render(request, 'core/events.html', {
        'form': form,
        'events': events_list,
        'past_events': past_events,
    })


@login_required
def event_detail(request, event_id):
    """View detailed information about an event and its demand prediction"""
    event = get_object_or_404(LocalEvent, id=event_id, user=request.user)
    
    # Generate demand prediction
    demand_ai = FoodDemandAI(request.user)
    demand_prediction = demand_ai.predict_demand_for_event(event)
    
    # Generate preparation plan
    prep_plan = demand_ai.generate_preparation_plan(event)
    
    # Get previous predictions for this event if any
    previous_predictions = DemandPrediction.objects.filter(
        user=request.user,
        event=event
    ).order_by('-created_at')[:3]
    
    return render(request, 'core/event_detail.html', {
        'event': event,
        'demand_prediction': demand_prediction,
        'prep_plan': prep_plan,
        'previous_predictions': previous_predictions,
    })


@login_required
def delete_event(request, event_id):
    """Delete/deactivate an event"""
    event = get_object_or_404(LocalEvent, id=event_id, user=request.user)
    if request.method == 'POST':
        event.is_active = False
        event.save()
        messages.success(request, f'Event "{event.event_name}" has been archived.')
    return redirect('events')


@login_required
def demand_prediction(request):
    """Main demand prediction hub"""
    demand_ai = FoodDemandAI(request.user)
    
    # Get upcoming predictions
    upcoming_events = LocalEvent.objects.filter(
        user=request.user,
        is_active=True,
        event_date__gte=timezone.localdate()
    ).order_by('event_date')[:7]
    
    predictions_list = []
    for event in upcoming_events:
        prediction = demand_ai.predict_demand_for_event(event)
        predictions_list.append(prediction)
    
    # Get next 7 days predictions
    next_7_days = []
    for i in range(7):
        date = timezone.localdate() + timedelta(days=i)
        daily_demand = demand_ai.predict_daily_demand(date)
        next_7_days.append(daily_demand)
    
    context = {
        'upcoming_predictions': predictions_list,
        'next_7_days': next_7_days,
        'upcoming_events_count': upcoming_events.count(),
    }
    
    return render(request, 'core/demand_prediction.html', context)


@login_required
def save_demand_prediction(request, event_id):
    """Save a demand prediction for an event"""
    event = get_object_or_404(LocalEvent, id=event_id, user=request.user)
    
    if request.method == 'POST':
        demand_ai = FoodDemandAI(request.user)
        prediction_data = demand_ai.predict_demand_for_event(event)
        
        # Save to database
        prediction = DemandPrediction.objects.create(
            user=request.user,
            event=event,
            prediction_date=timezone.localdate(),
            predicted_demand=prediction_data['total_demand'],
            confidence_score=prediction_data['confidence'],
            confidence_level='High' if prediction_data['confidence'] >= 80 else 'Medium' if prediction_data['confidence'] >= 60 else 'Low',
            reason=prediction_data['reason'],
            preparation_suggestion=f"Prepare {prediction_data['total_demand']:.0f} units per {prediction_data['event_type_multiplier']}x event multiplier. " +
                                   f"Suggestions: {', '.join(prediction_data['suggestions']['high_demand_items'][:3])}",
        )
        
        messages.success(request, 'Demand prediction saved successfully.')
        return redirect('event_detail', event_id=event_id)
    
    return redirect('event_detail', event_id=event_id)


@login_required
def food_preparation_plan(request):
    """View and manage food preparation plans"""
    form = FoodPreparationPlanForm(request.POST or None, user=request.user)
    
    if request.method == 'POST' and form.is_valid():
        plan = form.save(commit=False)
        plan.user = request.user
        plan.status = 'Planned'
        plan.save()
        messages.success(request, 'Food preparation plan created.')
        return redirect('food_preparation_plan')
    
    plans = FoodPreparationPlan.objects.filter(user=request.user).order_by('-plan_date')
    
    return render(request, 'core/food_preparation_plan.html', {
        'form': form,
        'plans': plans,
    })


@login_required
def plan_detail(request, plan_id):
    """View detailed food preparation plan"""
    plan = get_object_or_404(FoodPreparationPlan, id=plan_id, user=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ['In Progress', 'Completed', 'Cancelled']:
            plan.status = action
            plan.save()
            messages.success(request, f'Plan status updated to {action}.')
            return redirect('plan_detail', plan_id=plan_id)
    
    # Get related predictions if event exists
    related_predictions = []
    if plan.event:
        related_predictions = DemandPrediction.objects.filter(
            user=request.user,
            event=plan.event
        ).order_by('-created_at')[:5]
    
    return render(request, 'core/plan_detail.html', {
        'plan': plan,
        'related_predictions': related_predictions,
    })


@login_required
def generate_prep_from_event(request, event_id):
    """Generate a food preparation plan from an event"""
    event = get_object_or_404(LocalEvent, id=event_id, user=request.user)
    demand_ai = FoodDemandAI(request.user)
    
    # Generate preparation plan
    prep_data = demand_ai.generate_preparation_plan(event)
    attendees = max(event.estimated_attendees or 0, 1)
    per_person_average = prep_data['total_demand'] / attendees
    
    if request.method == 'POST':
        # Create the plan
        plan = FoodPreparationPlan.objects.create(
            user=request.user,
            event=event,
            plan_name=f"Preparation Plan - {event.event_name}",
            plan_date=event.event_date,
            description=f"Auto-generated plan for {event.event_name} event",
            items_to_prepare=str(prep_data['shopping_list']),
            estimated_servings=event.estimated_attendees,
        )
        
        messages.success(request, 'Food preparation plan created from event.')
        return redirect('plan_detail', plan_id=plan.id)
    
    return render(request, 'core/generate_prep_plan.html', {
        'event': event,
        'prep_plan': prep_data,
        'per_person_average': per_person_average,
    })
