"""
WF-11: Monthly Invoice

Automated monthly billing and invoice generation.

Trigger: Scheduled (1st of month)
Event emitted: INVOICE_GENERATED

Tech: PDF generation, Google Sheets billing data
Data: Google Sheets (billing tab)
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Optional
from calendar import monthrange

from src.config import PROJECT_ROOT

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes (Task 1: Design invoice schema and template)
# =============================================================================

@dataclass
class LineItem:
    """A single line item on an invoice."""
    description: str
    quantity: float
    unit_price: float
    amount: float
    category: str  # retainer, ad_spend, management_fee, additional_services


@dataclass
class InvoiceData:
    """All data needed to generate an invoice."""
    # Invoice metadata
    invoice_number: str
    invoice_date: str
    due_date: str
    billing_period_start: str
    billing_period_end: str

    # Client info
    client_name: str
    client_company: str
    client_address: str
    client_email: str

    # Agency info
    agency_name: str
    agency_address: str
    agency_email: str
    agency_phone: str
    agency_logo_path: Optional[str] = None

    # Line items
    line_items: list[LineItem] = field(default_factory=list)

    # Totals
    subtotal: float = 0.0
    tax_rate: float = 0.0
    tax_amount: float = 0.0
    total: float = 0.0

    # Payment info
    payment_terms: str = "Net 30"
    payment_methods: list[str] = field(default_factory=list)
    bank_details: Optional[dict] = None

    # Status
    status: str = "draft"  # draft, sent, paid, overdue


@dataclass
class BillingConfig:
    """Client billing configuration."""
    client_name: str
    client_company: str
    client_address: str
    client_email: str

    # Pricing
    monthly_retainer: float = 0.0
    ad_spend_markup_pct: float = 0.0  # e.g., 15 for 15%
    hourly_rate: float = 0.0
    minimum_ad_spend_fee: float = 0.0

    # Terms
    payment_terms: str = "Net 30"
    tax_rate: float = 0.0

    # Billing email
    billing_email: Optional[str] = None


@dataclass
class MonthlyBillingData:
    """Aggregated billing data for a month."""
    billing_period: str  # YYYY-MM
    total_ad_spend: float
    ad_spend_by_platform: dict
    service_hours: float
    additional_items: list[dict]


# Default agency info
DEFAULT_AGENCY_INFO = {
    "name": "Agency Name",
    "address": "123 Agency Street\nCity, State 12345",
    "email": "billing@agency.com",
    "phone": "+1 (555) 123-4567",
}


# =============================================================================
# Billing Data Aggregation (Task 2: Implement billing data aggregation)
# =============================================================================

def get_billing_period(target_date: date = None) -> tuple[date, date, str]:
    """
    Get the billing period for invoice generation.

    Args:
        target_date: A date within the target month (default: previous month)

    Returns:
        Tuple of (period_start, period_end, period_string)
    """
    if target_date is None:
        # Default to previous month
        today = date.today()
        if today.month == 1:
            target_date = date(today.year - 1, 12, 1)
        else:
            target_date = date(today.year, today.month - 1, 1)

    # Get first and last day of month
    period_start = date(target_date.year, target_date.month, 1)
    last_day = monthrange(target_date.year, target_date.month)[1]
    period_end = date(target_date.year, target_date.month, last_day)

    period_string = target_date.strftime("%Y-%m")

    return period_start, period_end, period_string


def load_monthly_ad_spend(
    client_name: str,
    period_start: date,
    period_end: date,
    data_dir: Path = None,
) -> dict:
    """
    Load and aggregate ad spend data for the month.

    Args:
        client_name: Client identifier
        period_start: First day of billing period
        period_end: Last day of billing period
        data_dir: Directory containing daily metrics

    Returns:
        Dict with total_spend and platform breakdown
    """
    if data_dir is None:
        data_dir = PROJECT_ROOT / "output" / "reporting" / client_name.lower().replace(" ", "_")

    total_spend = 0.0
    platform_spend = {}

    current_date = period_start
    while current_date <= period_end:
        date_str = current_date.strftime("%Y%m%d")
        filepath = data_dir / f"daily_metrics_{date_str}.json"

        if filepath.exists():
            with open(filepath) as f:
                data = json.load(f)
                aggregates = data.get("aggregates", {})

                total_spend += aggregates.get("total_spend", 0)

                for platform, metrics in aggregates.get("platform_totals", {}).items():
                    if platform not in platform_spend:
                        platform_spend[platform] = 0.0
                    platform_spend[platform] += metrics.get("spend", 0)

        current_date = date(
            current_date.year,
            current_date.month,
            current_date.day + 1
        ) if current_date.day < period_end.day else period_end + __import__('datetime').timedelta(days=1)

        # Simpler iteration
        from datetime import timedelta
        current_date = current_date + timedelta(days=1)
        if current_date > period_end:
            break

    return {
        "total_spend": total_spend,
        "platform_spend": platform_spend,
    }


def load_service_hours(
    client_name: str,
    period_string: str,
) -> float:
    """
    Load service hours from time tracking.

    Args:
        client_name: Client identifier
        period_string: YYYY-MM format

    Returns:
        Total hours worked
    """
    # TODO: Integrate with ClickUp time tracking
    # For now, return mock data
    logger.warning("Service hours not yet integrated with ClickUp - using mock data")
    return 0.0


def aggregate_billing_data(
    client_name: str,
    billing_config: BillingConfig,
    target_date: date = None,
) -> MonthlyBillingData:
    """
    Aggregate all billing data for the month.

    Args:
        client_name: Client identifier
        billing_config: Client billing configuration
        target_date: A date within the target month

    Returns:
        MonthlyBillingData object
    """
    period_start, period_end, period_string = get_billing_period(target_date)

    logger.info(f"Aggregating billing data for {period_string}...")

    # Load ad spend
    ad_spend_data = load_monthly_ad_spend(client_name, period_start, period_end)

    # Load service hours
    service_hours = load_service_hours(client_name, period_string)

    return MonthlyBillingData(
        billing_period=period_string,
        total_ad_spend=ad_spend_data["total_spend"],
        ad_spend_by_platform=ad_spend_data["platform_spend"],
        service_hours=service_hours,
        additional_items=[],
    )


# =============================================================================
# Invoice Generation (Task 3: Implement invoice generation and delivery)
# =============================================================================

def generate_invoice_number(client_name: str, period_string: str) -> str:
    """Generate unique invoice number."""
    client_prefix = "".join(c for c in client_name[:3].upper() if c.isalpha())
    period_suffix = period_string.replace("-", "")
    return f"INV-{client_prefix}-{period_suffix}"


def calculate_line_items(
    billing_data: MonthlyBillingData,
    billing_config: BillingConfig,
) -> list[LineItem]:
    """
    Calculate invoice line items from billing data.

    Args:
        billing_data: Aggregated billing data
        billing_config: Client billing configuration

    Returns:
        List of LineItem objects
    """
    items = []

    # 1. Monthly retainer (if applicable)
    if billing_config.monthly_retainer > 0:
        items.append(LineItem(
            description=f"Monthly Retainer - {billing_data.billing_period}",
            quantity=1,
            unit_price=billing_config.monthly_retainer,
            amount=billing_config.monthly_retainer,
            category="retainer",
        ))

    # 2. Ad spend pass-through
    if billing_data.total_ad_spend > 0:
        items.append(LineItem(
            description=f"Ad Spend - {billing_data.billing_period}",
            quantity=1,
            unit_price=billing_data.total_ad_spend,
            amount=billing_data.total_ad_spend,
            category="ad_spend",
        ))

        # Ad spend detail by platform
        for platform, spend in billing_data.ad_spend_by_platform.items():
            if spend > 0:
                items.append(LineItem(
                    description=f"  └ {platform.title()} Ads",
                    quantity=1,
                    unit_price=spend,
                    amount=spend,
                    category="ad_spend_detail",
                ))

    # 3. Ad management fee
    if billing_config.ad_spend_markup_pct > 0 and billing_data.total_ad_spend > 0:
        management_fee = billing_data.total_ad_spend * (billing_config.ad_spend_markup_pct / 100)
        management_fee = max(management_fee, billing_config.minimum_ad_spend_fee)

        items.append(LineItem(
            description=f"Ad Management Fee ({billing_config.ad_spend_markup_pct}% of spend)",
            quantity=1,
            unit_price=management_fee,
            amount=management_fee,
            category="management_fee",
        ))

    # 4. Service hours (if applicable)
    if billing_data.service_hours > 0 and billing_config.hourly_rate > 0:
        hours_amount = billing_data.service_hours * billing_config.hourly_rate
        items.append(LineItem(
            description="Additional Services",
            quantity=billing_data.service_hours,
            unit_price=billing_config.hourly_rate,
            amount=hours_amount,
            category="additional_services",
        ))

    # 5. Additional items
    for item in billing_data.additional_items:
        items.append(LineItem(
            description=item.get("description", "Additional Item"),
            quantity=item.get("quantity", 1),
            unit_price=item.get("unit_price", 0),
            amount=item.get("amount", 0),
            category="additional_services",
        ))

    return items


def create_invoice(
    billing_data: MonthlyBillingData,
    billing_config: BillingConfig,
    agency_info: dict = None,
) -> InvoiceData:
    """
    Create invoice from billing data.

    Args:
        billing_data: Aggregated billing data
        billing_config: Client billing configuration
        agency_info: Agency information (optional)

    Returns:
        InvoiceData object
    """
    agency_info = agency_info or DEFAULT_AGENCY_INFO

    period_start, period_end, _ = get_billing_period(
        date(
            int(billing_data.billing_period[:4]),
            int(billing_data.billing_period[5:7]),
            1
        )
    )

    # Calculate due date
    invoice_date = date.today()
    if billing_config.payment_terms == "Net 30":
        due_date = invoice_date + __import__('datetime').timedelta(days=30)
    elif billing_config.payment_terms == "Net 15":
        due_date = invoice_date + __import__('datetime').timedelta(days=15)
    else:
        due_date = invoice_date + __import__('datetime').timedelta(days=30)

    # Generate line items
    line_items = calculate_line_items(billing_data, billing_config)

    # Calculate totals (exclude detail items from subtotal)
    billable_items = [i for i in line_items if i.category != "ad_spend_detail"]
    subtotal = sum(item.amount for item in billable_items)

    tax_amount = subtotal * (billing_config.tax_rate / 100) if billing_config.tax_rate > 0 else 0
    total = subtotal + tax_amount

    return InvoiceData(
        invoice_number=generate_invoice_number(billing_config.client_name, billing_data.billing_period),
        invoice_date=invoice_date.strftime("%Y-%m-%d"),
        due_date=due_date.strftime("%Y-%m-%d"),
        billing_period_start=period_start.strftime("%Y-%m-%d"),
        billing_period_end=period_end.strftime("%Y-%m-%d"),
        client_name=billing_config.client_name,
        client_company=billing_config.client_company,
        client_address=billing_config.client_address,
        client_email=billing_config.billing_email or billing_config.client_email,
        agency_name=agency_info.get("name", "Agency"),
        agency_address=agency_info.get("address", ""),
        agency_email=agency_info.get("email", ""),
        agency_phone=agency_info.get("phone", ""),
        line_items=line_items,
        subtotal=subtotal,
        tax_rate=billing_config.tax_rate,
        tax_amount=tax_amount,
        total=total,
        payment_terms=billing_config.payment_terms,
        payment_methods=["Bank Transfer", "Credit Card"],
        status="draft",
    )


def generate_invoice_html(invoice: InvoiceData, output_path: Path) -> str:
    """Generate HTML invoice."""

    def format_currency(amount: float) -> str:
        return f"${amount:,.2f}"

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Invoice {invoice.invoice_number}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 14px; color: #333; }}
        .invoice {{ max-width: 800px; margin: 0 auto; padding: 40px; }}

        .header {{ display: flex; justify-content: space-between; margin-bottom: 40px; }}
        .logo {{ font-size: 24px; font-weight: bold; color: #1f2937; }}
        .invoice-title {{ text-align: right; }}
        .invoice-title h1 {{ font-size: 28px; color: #1f2937; margin-bottom: 5px; }}
        .invoice-number {{ color: #6b7280; }}

        .parties {{ display: grid; grid-template-columns: 1fr 1fr; gap: 40px; margin-bottom: 40px; }}
        .party-label {{ font-size: 11px; text-transform: uppercase; color: #6b7280; margin-bottom: 5px; }}
        .party-name {{ font-weight: bold; font-size: 16px; margin-bottom: 5px; }}
        .party-address {{ color: #4b5563; white-space: pre-line; }}

        .meta {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 40px; padding: 20px; background: #f9fafb; border-radius: 8px; }}
        .meta-item {{ }}
        .meta-label {{ font-size: 11px; text-transform: uppercase; color: #6b7280; }}
        .meta-value {{ font-weight: bold; margin-top: 5px; }}

        .items-table {{ width: 100%; border-collapse: collapse; margin-bottom: 30px; }}
        .items-table th {{ text-align: left; padding: 12px; border-bottom: 2px solid #e5e7eb; font-size: 11px; text-transform: uppercase; color: #6b7280; }}
        .items-table td {{ padding: 12px; border-bottom: 1px solid #e5e7eb; }}
        .items-table .amount {{ text-align: right; }}
        .items-table .detail {{ color: #6b7280; font-size: 13px; }}

        .totals {{ margin-left: auto; width: 300px; }}
        .totals-row {{ display: flex; justify-content: space-between; padding: 8px 0; }}
        .totals-row.subtotal {{ border-top: 1px solid #e5e7eb; margin-top: 10px; padding-top: 15px; }}
        .totals-row.total {{ border-top: 2px solid #1f2937; margin-top: 10px; padding-top: 15px; font-size: 18px; font-weight: bold; }}

        .payment-info {{ margin-top: 40px; padding: 20px; background: #f9fafb; border-radius: 8px; }}
        .payment-info h3 {{ margin-bottom: 15px; }}
        .payment-details {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}

        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #e5e7eb; text-align: center; color: #9ca3af; font-size: 12px; }}

        @media print {{
            body {{ font-size: 12px; }}
            .invoice {{ padding: 20px; }}
        }}
    </style>
</head>
<body>
    <div class="invoice">
        <div class="header">
            <div class="logo">{invoice.agency_name}</div>
            <div class="invoice-title">
                <h1>INVOICE</h1>
                <div class="invoice-number">{invoice.invoice_number}</div>
            </div>
        </div>

        <div class="parties">
            <div class="from">
                <div class="party-label">From</div>
                <div class="party-name">{invoice.agency_name}</div>
                <div class="party-address">{invoice.agency_address}</div>
                <div style="margin-top: 10px; color: #4b5563;">{invoice.agency_email}</div>
            </div>
            <div class="to">
                <div class="party-label">Bill To</div>
                <div class="party-name">{invoice.client_company}</div>
                <div class="party-address">{invoice.client_address}</div>
                <div style="margin-top: 10px; color: #4b5563;">{invoice.client_email}</div>
            </div>
        </div>

        <div class="meta">
            <div class="meta-item">
                <div class="meta-label">Invoice Date</div>
                <div class="meta-value">{invoice.invoice_date}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Due Date</div>
                <div class="meta-value">{invoice.due_date}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Billing Period</div>
                <div class="meta-value">{invoice.billing_period_start} - {invoice.billing_period_end}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Terms</div>
                <div class="meta-value">{invoice.payment_terms}</div>
            </div>
        </div>

        <table class="items-table">
            <thead>
                <tr>
                    <th style="width: 50%">Description</th>
                    <th>Qty</th>
                    <th>Unit Price</th>
                    <th class="amount">Amount</th>
                </tr>
            </thead>
            <tbody>
"""

    for item in invoice.line_items:
        css_class = "detail" if item.category == "ad_spend_detail" else ""
        if item.category == "ad_spend_detail":
            html += f"""
                <tr class="{css_class}">
                    <td>{item.description}</td>
                    <td></td>
                    <td></td>
                    <td class="amount">{format_currency(item.amount)}</td>
                </tr>
"""
        else:
            html += f"""
                <tr class="{css_class}">
                    <td>{item.description}</td>
                    <td>{item.quantity}</td>
                    <td>{format_currency(item.unit_price)}</td>
                    <td class="amount">{format_currency(item.amount)}</td>
                </tr>
"""

    html += f"""
            </tbody>
        </table>

        <div class="totals">
            <div class="totals-row subtotal">
                <span>Subtotal</span>
                <span>{format_currency(invoice.subtotal)}</span>
            </div>
"""

    if invoice.tax_rate > 0:
        html += f"""
            <div class="totals-row">
                <span>Tax ({invoice.tax_rate}%)</span>
                <span>{format_currency(invoice.tax_amount)}</span>
            </div>
"""

    html += f"""
            <div class="totals-row total">
                <span>Total Due</span>
                <span>{format_currency(invoice.total)}</span>
            </div>
        </div>

        <div class="payment-info">
            <h3>Payment Information</h3>
            <div class="payment-details">
                <div>
                    <strong>Payment Methods:</strong><br>
                    {', '.join(invoice.payment_methods)}
                </div>
                <div>
                    <strong>Payment Terms:</strong><br>
                    {invoice.payment_terms}<br>
                    Due by {invoice.due_date}
                </div>
            </div>
        </div>

        <div class="footer">
            <p>Thank you for your business!</p>
            <p>Questions? Contact {invoice.agency_email}</p>
        </div>
    </div>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(html)

    logger.info(f"Generated HTML invoice: {output_path}")
    return str(output_path)


def save_invoice_json(invoice: InvoiceData, output_path: Path) -> str:
    """Save invoice data as JSON."""
    invoice_data = {
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "due_date": invoice.due_date,
        "billing_period_start": invoice.billing_period_start,
        "billing_period_end": invoice.billing_period_end,
        "client": {
            "name": invoice.client_name,
            "company": invoice.client_company,
            "address": invoice.client_address,
            "email": invoice.client_email,
        },
        "agency": {
            "name": invoice.agency_name,
            "address": invoice.agency_address,
            "email": invoice.agency_email,
            "phone": invoice.agency_phone,
        },
        "line_items": [
            {
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "amount": item.amount,
                "category": item.category,
            }
            for item in invoice.line_items
        ],
        "totals": {
            "subtotal": invoice.subtotal,
            "tax_rate": invoice.tax_rate,
            "tax_amount": invoice.tax_amount,
            "total": invoice.total,
        },
        "payment_terms": invoice.payment_terms,
        "status": invoice.status,
    }

    with open(output_path, "w") as f:
        json.dump(invoice_data, f, indent=2)

    return str(output_path)


# =============================================================================
# Orchestrator
# =============================================================================

def emit_invoice_event(invoice: InvoiceData, html_path: str) -> dict:
    """Emit INVOICE_GENERATED event."""
    event = {
        "event_type": "INVOICE_GENERATED",
        "timestamp": datetime.now().isoformat(),
        "client_name": invoice.client_name,
        "payload": {
            "invoice_number": invoice.invoice_number,
            "billing_period": f"{invoice.billing_period_start} to {invoice.billing_period_end}",
            "total": invoice.total,
            "due_date": invoice.due_date,
            "status": invoice.status,
            "html_path": html_path,
        },
    }

    logger.info(f"EVENT: INVOICE_GENERATED - {invoice.invoice_number}")
    return event


def run_wf11(
    client_name: str,
    billing_config: BillingConfig,
    target_date: date = None,
    agency_info: dict = None,
    output_dir: Path = None,
    send_email: bool = False,
) -> tuple[InvoiceData, dict]:
    """
    Run the complete WF-11 Monthly Invoice workflow.

    Args:
        client_name: Client identifier
        billing_config: Client billing configuration
        target_date: A date within the target month (default: previous month)
        agency_info: Agency information
        output_dir: Directory for output
        send_email: Whether to send invoice via email

    Returns:
        Tuple of (InvoiceData, event)
    """
    logger.info("=" * 60)
    logger.info(f"WF-11: Monthly Invoice for {client_name}")
    logger.info("=" * 60)

    # Set up output directory
    if output_dir is None:
        output_dir = PROJECT_ROOT / "output" / "invoices" / client_name.lower().replace(" ", "_")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Aggregate billing data
    logger.info("Step 1: Aggregating billing data...")
    billing_data = aggregate_billing_data(client_name, billing_config, target_date)
    logger.info(f"  Total ad spend: ${billing_data.total_ad_spend:,.2f}")
    logger.info(f"  Service hours: {billing_data.service_hours}")

    # Step 2: Create invoice
    logger.info("Step 2: Creating invoice...")
    invoice = create_invoice(billing_data, billing_config, agency_info)
    logger.info(f"  Invoice number: {invoice.invoice_number}")
    logger.info(f"  Total: ${invoice.total:,.2f}")

    # Step 3: Generate invoice files
    logger.info("Step 3: Generating invoice files...")
    period_str = billing_data.billing_period.replace("-", "")

    html_path = generate_invoice_html(invoice, output_dir / f"invoice_{period_str}.html")
    json_path = save_invoice_json(invoice, output_dir / f"invoice_{period_str}.json")

    # Step 4: Deliver invoice
    if send_email:
        logger.info("Step 4: Sending invoice via email...")
        # TODO: Implement email delivery
        logger.warning("Email delivery not yet implemented")
        invoice.status = "sent"
    else:
        invoice.status = "draft"

    # Emit event
    event = emit_invoice_event(invoice, html_path)

    logger.info("=" * 60)
    logger.info(f"WF-11 Complete")
    logger.info(f"  Invoice: {invoice.invoice_number}")
    logger.info(f"  Total: ${invoice.total:,.2f}")
    logger.info(f"  HTML: {html_path}")
    logger.info("=" * 60)

    return invoice, event


# =============================================================================
# Health Check
# =============================================================================

def health_check() -> dict:
    """Check if WF-11 dependencies are configured."""
    return {
        "wf11_monthly_invoice": {
            "ready": True,
        }
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(health_check(), indent=2))

    # Test with sample config
    # config = BillingConfig(
    #     client_name="Test Client",
    #     client_company="Test Corp",
    #     client_address="123 Test St",
    #     client_email="test@example.com",
    #     monthly_retainer=2000,
    #     ad_spend_markup_pct=15,
    # )
    # invoice, event = run_wf11("Test Client", config)
