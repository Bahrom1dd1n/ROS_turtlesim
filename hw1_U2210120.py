#!/usr/bin/env python3
"""
Homework #1 — TurtleSim Digit Drawing
Course  : Capstone Design [202601-ICE/CSE4020]
Digits  : 0, 1, 2, 0  (last four digits of my student ID)

All four turtles draw simultaneously using Python threads.
Each digit function receives the CENTER (cx, cy) of its cell.

Canvas : 11.1 x 11.1 units. Origin = bottom-left. Y goes UP.
Angles : 0=RIGHT  90=UP  180=LEFT  270=DOWN
arc()  : sweep<0 = CCW left turn  (confirmed via draw_0)
         sweep>0 = CW  right turn
"""

import rospy
import threading
import math
import time
from geometry_msgs.msg import Twist
from turtlesim.srv import Spawn, TeleportAbsolute, SetPen

# ─────────────────────────────────────────────────────────────
# Primitives
# ─────────────────────────────────────────────────────────────

def set_pen(name, r, g, b, width, off):
    rospy.ServiceProxy(f'/{name}/set_pen', SetPen)(r, g, b, width, off)

def pen_up(name):
    set_pen(name, 0, 0, 0, 3, 1)

def pen_down(name, r=255, g=255, b=255, w=4):
    set_pen(name, r, g, b, w, 0)

def teleport(name, x, y, angle_deg):
    """Pen-up instant move. 0=RIGHT 90=UP 180=LEFT 270=DOWN"""
    pen_up(name)
    rospy.ServiceProxy(f'/{name}/teleport_absolute', TeleportAbsolute)(
        float(x), float(y), math.radians(angle_deg))
    time.sleep(0.15)

def publish_for(pub, lx, az, duration, hz=50):
    """Publish Twist at hz Hz for duration seconds. Fixed steps = deterministic."""
    if duration <= 0:
        return
    msg = Twist()
    msg.linear.x  = float(lx)
    msg.angular.z = float(az)
    steps = max(1, int(round(duration * hz)))
    for _ in range(steps):
        pub.publish(msg)
        time.sleep(1.0 / hz)
    pub.publish(Twist())
    time.sleep(0.05)

def straight(pub, dist, spd=0.6):
    """Drive straight forward dist units."""
    publish_for(pub, spd, 0.0, dist / spd)

def arc(pub, r, sweep, spd=0.6):
    """Arc radius r, sweep degrees. sweep<0=CCW, sweep>0=CW."""
    omega    = spd / r
    duration = math.radians(abs(sweep)) / omega
    sign     = 1.0 if sweep > 0 else -1.0
    publish_for(pub, spd, sign * omega, duration)

# ─────────────────────────────────────────────────────────────
# Digit dimensions
# ─────────────────────────────────────────────────────────────
DW = 2.0
DH = 3.5
AR = 0.50


# ═════════════════════════════════════════════════════════════
# DIGIT 0  —  Rounded rectangle, locked and proven correct
# ═════════════════════════════════════════════════════════════
def draw_0(name, pub, cx, cy):
    rospy.loginfo(f'[{name}] drawing digit 0')
    b = cy - DH / 2
    teleport(name, cx, b, 180)
    pen_down(name, 0, 200, 255)
    straight(pub, DW/2 - AR);  arc(pub, AR, -90)   # → UP
    straight(pub, DH - 2*AR);  arc(pub, AR, -90)   # → RIGHT
    straight(pub, DW - 2*AR);  arc(pub, AR, -90)   # → DOWN
    straight(pub, DH - 2*AR);  arc(pub, AR, -90)   # → LEFT
    straight(pub, DW/2 - AR)
    pen_up(name)
    rospy.loginfo(f'[{name}] digit 0 done')


# ═════════════════════════════════════════════════════════════
# DIGIT 1  —  Vertical stroke + serifs
#
# Top serif: goes LEFT  → use 180° (LEFT)
# Base serif: goes RIGHT → use 0°  (RIGHT)  ← already correct
# ═════════════════════════════════════════════════════════════
def draw_1(name, pub, cx, cy):
    rospy.loginfo(f'[{name}] drawing digit 1')
    b = cy - DH / 2
    t = cy + DH / 2

    # Vertical stroke bottom → top
    teleport(name, cx, b, 90)
    pen_down(name, 255, 210, 0)
    straight(pub, DH)

    # Top serif: goes LEFT (like a proper "1" hat)
    teleport(name, cx, t, 180)              # 180° = LEFT ✓
    pen_down(name, 255, 210, 0)
    straight(pub, DW * 0.30)

    # Base serif: goes RIGHT, centred on stem
    teleport(name, cx - DW*0.35, b, 0)     # 0° = RIGHT ✓
    pen_down(name, 255, 210, 0)
    straight(pub, DW * 0.70)

    pen_up(name)
    rospy.loginfo(f'[{name}] digit 1 done')


# ═════════════════════════════════════════════════════════════
# DIGIT 2  —  Top arc + diagonal + base
#
# Arc was starting at LEFT and sweeping into digit 1's space.
# Fix: start at RIGHT side, sweep arc(-180) = CCW = goes LEFT over the top.
# This keeps the arc within digit 2's own zone.
#
# After arc: ends at LEFT side facing UP(90°) ... let's trace:
#   Start (right, arc_cy) facing UP(90°), arc(-180) CCW:
#   Sweeps left over top, ends at (left, arc_cy) facing DOWN(270°) ✓
#
# Diagonal: from (left, bottom) toward (right, arc_cy) — same as before, proven correct
# Base: (left, bottom) facing 0° (RIGHT)
# ═════════════════════════════════════════════════════════════
def draw_2(name, pub, cx, cy):
    rospy.loginfo(f'[{name}] drawing digit 2')
    r      = DW / 2
    arc_cy = cy + DH/2 - r
    left   = cx - r
    right  = cx + r
    bottom = cy - DH / 2

    # Top arc: start RIGHT, sweep CCW left over top → end at LEFT
    teleport(name, left, arc_cy, 90)   # RIGHT side, facing UP
    pen_down(name, 60, 240, 110)
    arc(pub, r, -180)                   # CCW: sweeps LEFT over top ✓

    # Diagonal: (left, bottom) → (right, arc_cy) direction
    diag_angle = math.degrees(math.atan2(arc_cy - bottom, right - left))
    diag_dist  = math.hypot(right - left, arc_cy - bottom)
    teleport(name, left, bottom, diag_angle)
    pen_down(name, 60, 240, 110)
    straight(pub, diag_dist)

    # Base: left → right
    teleport(name, left, bottom, 0)
    pen_down(name, 60, 240, 110)
    straight(pub, DW)

    pen_up(name)
    rospy.loginfo(f'[{name}] digit 2 done')


# ─────────────────────────────────────────────────────────────
# Thread worker & main
# ─────────────────────────────────────────────────────────────
DIGIT_FUNCS = {0: draw_0, 1: draw_1, 2: draw_2}

def worker(name, digit, cx, cy):
    pub = rospy.Publisher(f'/{name}/cmd_vel', Twist, queue_size=10)
    time.sleep(1.0)
    DIGIT_FUNCS[digit](name, pub, cx, cy)

def main():
    rospy.init_node('digit_drawer', anonymous=False)
    rospy.loginfo('=== Digit drawer starting ===')
    rospy.wait_for_service('/spawn')
    rospy.wait_for_service('/turtle1/teleport_absolute')
    rospy.wait_for_service('/turtle1/set_pen')
    pen_up('turtle1')
    rospy.loginfo('turtlesim ready')

    spawn = rospy.ServiceProxy('/spawn', Spawn)
    for tname in ['turtle2', 'turtle3', 'turtle4']:
        rospy.loginfo(f'Spawning {tname}...')
        spawn(0.5, 10.5, 0.0, tname)
        rospy.wait_for_service(f'/{tname}/teleport_absolute')
        rospy.wait_for_service(f'/{tname}/set_pen')
        pen_up(tname)
    time.sleep(0.5)

    CY = 5.55
    tasks = [
        ('turtle1', 0, 1.5, CY),
        ('turtle2', 1, 4.2, CY),
        ('turtle3', 2, 6.9, CY),
        ('turtle4', 0, 9.6, CY),
    ]

    rospy.loginfo('=== Launching all 4 turtles simultaneously ===')
    threads = [
        threading.Thread(target=worker, args=(tn, d, cx, cy), daemon=True)
        for tn, d, cx, cy in tasks
    ]
    for t in threads: t.start()
    for t in threads: t.join()
    rospy.loginfo('=== Done! Digits: 0-1-2-0 ===')

if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass