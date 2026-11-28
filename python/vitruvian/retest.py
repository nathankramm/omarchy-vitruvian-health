"""When a value reads as old (D185): past twice its normal retest interval, since one missed cycle is
normal life and two mean it is no longer current. Every limit lives here. The display paints such a date
in the attention color and says nothing more; the agent and the check treat every value as current."""

from .checkin import FITNESS_EVERY_DAYS, TAPE_EVERY_DAYS
from .clock import day_of

TAPE_DAYS = 2 * TAPE_EVERY_DAYS
FITNESS_DAYS = 2 * FITNESS_EVERY_DAYS
# most people do labs once or twice a year
LAB_DAYS = 365
# a weigh-in comes about weekly at the least, and it feeds the 7-day average and the energy estimate
WEIGHT_DAYS = 14
# HRV is read on its 30-day average, so twice that window (round 25: a WHOOP's HRV years old read as current)
HRV_DAYS = 60
HRV = ("hrv_sdnn", "hrv_rmssd")


def is_old(date, today, limit):
    return (today - day_of(date)).days > limit
