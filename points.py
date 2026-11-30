"""
All points are computed HERE, on the server.
Never trust a points value sent by the browser.
"""

BASE = {"Easy": 50, "Moderate": 100, "Hard": 200}
SELF_REPORTED_SHARE = 0.50   # manual log earns 50%
REPEAT_SHARE = 0.25          # a trail already logged before earns 25%
MAX_PAID_HIKES_PER_DAY = 2   # a 3rd hike on the same day earns 0

def calculate_points(difficulty, km, gain_m):
    """Full points for one hike.

    points = base + distance bonus + climb bonus
      base           50 Easy / 100 Moderate / 200 Hard
      distance bonus 5 per km, capped at 100
      climb bonus    1 per 20 m of gain, capped at 100
    """
    base = BASE.get(difficulty, BASE["Easy"])
    distance_bonus = min(int(5 * km), 100) # we used min cause of the cap of 100
    climb_bonus = min(int(gain_m // 20), 100)
    return base + distance_bonus + climb_bonus

def award_points(full_points, verified, is_repeat, paid_hikes_today):
    """Apply the fair-use rules to the full points of a hike.

    verified          True for a GPS-verified hike, False for self-reported
    is_repeat         True if this member already logged this trail before
    paid_hikes_today  how many of the member's hikes TODAY already earned points
    """
    if paid_hikes_today >= MAX_PAID_HIKES_PER_DAY:
        return 0
    share = 1.0 if verified else SELF_REPORTED_SHARE
    if is_repeat:
        share *= REPEAT_SHARE
    return int(full_points * share)

