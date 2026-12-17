from decimal import Decimal
from rest_framework import status
from rest_framework.response import Response
from pharmacy.models import InventoryItem

MAX_PACKS_PER_ITEM = 5


def validate_and_price_items(pharmacy, raw_items):
    """Lock target inventory rows and validate quantities, schedule rules, and stock levels."""
    item_ids = [int(i['inventory_item_id']) for i in raw_items]
    inv_map = {
        inv.id: inv
        for inv in InventoryItem.objects.select_for_update()
        .select_related('medicine__molecule')
        .filter(id__in=item_ids, pharmacy=pharmacy, is_available=True)
    }
    if len(inv_map) != len(set(item_ids)):
        return None, Response(
            {'detail': 'All items must belong to the same verified pharmacy and be available.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    has_pom = False
    has_otc = False
    total = Decimal('0.00')
    items_data = []

    for entry in raw_items:
        inv = inv_map[int(entry['inventory_item_id'])]
        qty = int(entry.get('quantity', 1))
        if qty <= 0 or qty > MAX_PACKS_PER_ITEM:
            return None, Response(
                {'detail': f'Quantity must be between 1 and {MAX_PACKS_PER_ITEM} packs per item.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if inv.medicine.schedule_class == 'CONTROLLED_BLOCKED':
            return None, Response(
                {'detail': 'Controlled narcotics cannot be reserved online.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if inv.available_quantity < qty:
            return None, Response(
                {'detail': f'Insufficient stock for {inv.medicine.molecule.name}. Available: {inv.available_quantity}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if inv.medicine.requires_prescription:
            has_pom = True
        else:
            has_otc = True
        subtotal = inv.price_kes * qty
        total += subtotal
        items_data.append((inv, qty, subtotal))

    return {'items_data': items_data, 'total': total, 'has_pom': has_pom, 'has_otc': has_otc}, None


def lock_inventory_for_reservation(reservation):
    """Move reserved item quantities from available_quantity to reserved_quantity."""
    for item in reservation.items.select_related('inventory_item__medicine__molecule').all():
        inv = InventoryItem.objects.select_for_update().get(pk=item.inventory_item_id)
        if inv.available_quantity < item.quantity:
            return Response(
                {'detail': f'Insufficient stock for {inv.medicine.molecule.name}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        inv.available_quantity -= item.quantity
        inv.reserved_quantity += item.quantity
        inv.save(update_fields=['available_quantity', 'reserved_quantity', 'updated_at'])
    return None
