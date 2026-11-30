"""
The app calls seed_if_empty() on startup, so the catalog appears
automatically, locally and on Render.
Costs follow the proposal: badges 150-300, vouchers 800, gear 1500-3000.
"""
from models import db, Reward

CATALOG = [
    # name, category, description, cost, stock
    ("Trail Starter Badge", "badge", "Your first step on Lebanon's trails.", 150, 9999),
    ("Cedar Guardian Badge", "badge", "For hikers who leave no trace.", 250, 9999),
    ("Summit Seeker Badge", "badge", "For those who love a big climb.", 300, 9999),
    ("Mountain Lunch Voucher", "voucher", "A meal at a partner restaurant near a trail.", 800, 50),
    ("Coffee & Manakish Voucher", "voucher", "Breakfast before an early hike.", 800, 50),
    ("Trail Water Bottle", "gear", "1 L insulated steel bottle.", 1500, 20),
    ("Hiking Socks Pack", "gear", "Three pairs of merino hiking socks.", 2000, 15),
    ("Daypack 20 L", "gear", "Light backpack for day hikes.", 3000, 10),
]


def seed_if_empty():
    """Add the catalog only if the Reward table is empty. Returns rows added."""
    if Reward.query.first():
        return 0
    for name, category, description, cost, stock in CATALOG:
        db.session.add(Reward(name=name, category=category,
                              description=description, cost=cost, stock=stock))
    db.session.commit() # all rows added in one transaction
    return len(CATALOG) # number of rows added