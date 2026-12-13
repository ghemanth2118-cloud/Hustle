"""Pre-seeded Kinematics chapter concepts, prerequisite edges, and MCQs.

Grounded in backend/tests/eval/kinematics_chapter.pdf and aligned with
docs/04-database-schema.md, docs/06-algorithms.md (Section 10), and
docs/11-test-plan-and-demo-script.md (Section 6).
"""

from __future__ import annotations

from typing import Any

DEMO_DOCUMENT_TITLE = "Kinematics.pdf"
DEMO_DOCUMENT_SUBJECT = "Physics"
DEMO_RAW_TEXT = (
    "[Page 1]\n"
    "Kinematics describes the motion of objects without considering the forces that cause it. "
    "Physical quantities are measured in SI units and checked via dimensional analysis. "
    "Scalars have magnitude only, while vectors have both magnitude and direction. "
    "A coordinate frame provides the origin and axes for position. "
    "Distance is total path length, whereas displacement is net change in position.\n\n"
    "[Page 2]\n"
    "Vectors are combined geometrically or by resolving them into perpendicular horizontal and "
    "vertical components using right-triangle trigonometry: Ax = A cos(theta) and Ay = A sin(theta).\n\n"
    "[Page 3]\n"
    "Average speed equals total distance divided by time, while average velocity equals displacement "
    "divided by time. Instantaneous velocity is the rate of change of position. "
    "Acceleration is the rate of change of velocity, including changes in speed or direction.\n\n"
    "[Page 4]\n"
    "For motion with constant acceleration along a line, the kinematic equations relate "
    "initial velocity u, final velocity v, acceleration a, displacement s, and time t: "
    "v = u + at, s = ut + 0.5 a t^2, and v^2 = u^2 + 2as.\n\n"
    "[Page 5]\n"
    "Free fall is vertical motion solely under gravity with constant downward acceleration g = 9.8 m/s^2 "
    "regardless of mass. At the peak of an upward throw, vertical velocity is zero while acceleration remains g downward.\n\n"
    "[Page 6]\n"
    "Projectile motion combines independent horizontal motion at constant velocity (ax = 0) "
    "and vertical motion under constant gravity (ay = -g). Maximum horizontal range on level ground occurs at 45 degrees.\n\n"
    "[Page 7]\n"
    "Relative velocity compares the motion of an object across different moving reference frames "
    "using vector subtraction: v_A|B = v_A - v_B.\n\n"
    "[Page 8]\n"
    "On motion graphs, the slope of a position-time graph gives instantaneous velocity, "
    "the slope of a velocity-time graph gives acceleration, and the signed area under a velocity-time graph gives net displacement."
)
DEMO_PAGE_COUNT = 8

SEED_CONCEPTS: list[dict[str, Any]] = [
    {
        "name": "Units & Dimensions",
        "description": "SI base units and dimensional consistency checks in kinematics equations.",
        "source_page": 1,
        "weight": 1,
        "order_index": 1,
        "prerequisites": [],
    },
    {
        "name": "Scalars",
        "description": "Physical quantities fully described by magnitude and units without direction.",
        "source_page": 1,
        "weight": 1,
        "order_index": 2,
        "prerequisites": ["Units & Dimensions"],
    },
    {
        "name": "Coordinate Frames",
        "description": "Reference origin and perpendicular axes used to specify position and sign.",
        "source_page": 1,
        "weight": 1,
        "order_index": 3,
        "prerequisites": [],
    },
    {
        "name": "Trigonometry",
        "description": "Sine, cosine, and tangent ratios linking angles and sides in right triangles.",
        "source_page": 2,
        "weight": 2,
        "order_index": 4,
        "prerequisites": [],
    },
    {
        "name": "Vectors",
        "description": "Quantities possessing both magnitude and direction that add geometrically.",
        "source_page": 2,
        "weight": 3,
        "order_index": 5,
        "prerequisites": [],
    },
    {
        "name": "Displacement",
        "description": "Straight-line net change in position from start to finish with direction.",
        "source_page": 1,
        "weight": 2,
        "order_index": 6,
        "prerequisites": ["Scalars", "Coordinate Frames"],
    },
    {
        "name": "Vector Components",
        "description": "Resolving a 2D vector into perpendicular x and y components via trigonometry.",
        "source_page": 2,
        "weight": 3,
        "order_index": 7,
        "prerequisites": ["Vectors", "Trigonometry"],
    },
    {
        "name": "Velocity",
        "description": "Rate of change of displacement with respect to time, including direction.",
        "source_page": 3,
        "weight": 3,
        "order_index": 8,
        "prerequisites": ["Displacement"],
    },
    {
        "name": "Acceleration",
        "description": "Rate at which velocity changes in magnitude, direction, or both.",
        "source_page": 3,
        "weight": 3,
        "order_index": 9,
        "prerequisites": ["Velocity", "Coordinate Frames"],
    },
    {
        "name": "Kinematic Equations",
        "description": "Constant-acceleration formulas linking displacement, velocity, acceleration, and time.",
        "source_page": 4,
        "weight": 2,
        "order_index": 10,
        "prerequisites": ["Velocity", "Acceleration"],
    },
    {
        "name": "Motion Graphs",
        "description": "Interpreting slopes and signed areas on position-time and velocity-time graphs.",
        "source_page": 8,
        "weight": 2,
        "order_index": 11,
        "prerequisites": ["Velocity", "Acceleration"],
    },
    {
        "name": "Free Fall",
        "description": "Vertical motion under constant gravitational acceleration g = 9.8 m/s^2.",
        "source_page": 5,
        "weight": 2,
        "order_index": 12,
        "prerequisites": ["Kinematic Equations"],
    },
    {
        "name": "Projectile Motion",
        "description": "2D motion combining constant horizontal velocity and vertical free fall.",
        "source_page": 6,
        "weight": 3,
        "order_index": 13,
        "prerequisites": ["Vector Components", "Kinematic Equations"],
    },
    {
        "name": "Relative Velocity",
        "description": "Velocity of an object measured relative to a moving observer or frame.",
        "source_page": 7,
        "weight": 2,
        "order_index": 14,
        "prerequisites": ["Vectors", "Velocity"],
    },
]

SEED_QUESTIONS: dict[str, list[dict[str, Any]]] = {
    "Units & Dimensions": [
        {
            "difficulty": 1,
            "text": "What is the standard SI unit for acceleration?",
            "options": ["m/s", "m/s^2", "m * s", "km/h"],
            "correct_idx": 1,
            "explanation": "Acceleration is velocity change per unit time, giving meters per second squared (m/s^2).",
            "misconceptions": {
                "0": "You selected the unit of velocity (m/s) rather than rate of change of velocity.",
                "2": "You multiplied meters by seconds instead of dividing velocity by time twice.",
                "3": "Kilometers per hour is a non-SI unit of speed, not acceleration.",
            },
        },
        {
            "difficulty": 2,
            "text": "In the equation s = ut + 0.5at^2, what must be the dimensions of the term 0.5at^2?",
            "options": ["Length (L)", "Velocity (L/T)", "Time (T)", "Acceleration (L/T^2)"],
            "correct_idx": 0,
            "explanation": "Every added term in a valid physical equation must match the dimension of displacement s, which is length L.",
            "misconceptions": {
                "1": "You dropped one factor of time when multiplying (L/T^2) by T^2.",
                "2": "Time has dimension T, whereas multiplying acceleration by time squared cancels T^2.",
                "3": "You kept the dimension of acceleration without multiplying by t^2.",
            },
        },
        {
            "difficulty": 3,
            "text": "If position follows x = bt^3 where x is in meters and t is in seconds, what are the units of b?",
            "options": ["m/s", "m/s^2", "m/s^3", "m * s^3"],
            "correct_idx": 2,
            "explanation": "Since bt^3 must have units of meters, b must have units m / s^3 to cancel s^3.",
            "misconceptions": {
                "0": "You assumed a linear relation x = vt instead of the cubic time dependence t^3.",
                "1": "You used s^2 as if the term were quadratic like 0.5at^2.",
                "3": "You multiplied by s^3 instead of dividing meters by s^3.",
            },
        },
    ],
    "Scalars": [
        {
            "difficulty": 1,
            "text": "Which of the following kinematics quantities is a scalar?",
            "options": ["Displacement", "Velocity", "Distance", "Acceleration"],
            "correct_idx": 2,
            "explanation": "Distance measures total path length using magnitude only, with no direction.",
            "misconceptions": {
                "0": "Displacement requires both magnitude and direction from start to finish.",
                "1": "Velocity includes both speed and direction of motion.",
                "3": "Acceleration is a vector describing how velocity changes in magnitude or direction.",
            },
        },
        {
            "difficulty": 2,
            "text": "A cyclist rides 3 km east and then 4 km north. What scalar distance did the cyclist travel?",
            "options": ["5 km", "7 km", "1 km", "12 km"],
            "correct_idx": 1,
            "explanation": "Distance is a scalar sum of path lengths: 3 km + 4 km = 7 km.",
            "misconceptions": {
                "0": "5 km is the magnitude of the net vector displacement, not total distance traveled.",
                "2": "You subtracted the two segment lengths instead of adding the full path.",
                "3": "You multiplied the segment distances instead of summing them.",
            },
        },
        {
            "difficulty": 3,
            "text": "Why can two scalar speeds add arithmetically while two velocities of equal magnitude can sum to zero?",
            "options": [
                "Speeds are always negative numbers",
                "Scalars depend on mass while vectors do not",
                "Velocities carry direction, so opposite vectors cancel",
                "Scalars are measured in different units than vectors",
            ],
            "correct_idx": 2,
            "explanation": "Speed is non-negative magnitude only, whereas opposite directions cause vector velocities to cancel.",
            "misconceptions": {
                "0": "Speed is always non-negative, never negative.",
                "1": "Neither speed nor velocity depends on mass in kinematics.",
                "3": "Speed and velocity share the exact same SI units (m/s).",
            },
        },
    ],
    "Coordinate Frames": [
        {
            "difficulty": 1,
            "text": "In a 1D coordinate frame where +x points east, how is a 12 m displacement west written?",
            "options": ["+12 m", "-12 m", "0 m", "+12 m/s"],
            "correct_idx": 1,
            "explanation": "Motion opposite to the chosen positive axis is represented with a negative sign (-12 m).",
            "misconceptions": {
                "0": "You ignored the chosen positive east axis and dropped the negative sign for west.",
                "2": "The object moved 12 m from its start, so displacement is non-zero.",
                "3": "Meters per second is velocity, whereas displacement has units of meters.",
            },
        },
        {
            "difficulty": 2,
            "text": "If upward is chosen as the +y axis, what is the vertical acceleration a_y of a freely falling ball?",
            "options": ["+9.8 m/s^2", "-9.8 m/s^2", "0 m/s^2", "+4.9 m/s^2"],
            "correct_idx": 1,
            "explanation": "Gravity pulls downward, opposite to the +y upward axis, so a_y = -9.8 m/s^2.",
            "misconceptions": {
                "0": "You forgot that downward vectors take a negative sign when upward is positive.",
                "2": "Gravity acts continuously during free fall, so acceleration is never zero.",
                "3": "4.9 comes from 0.5g in displacement formulas, not the acceleration itself.",
            },
        },
        {
            "difficulty": 3,
            "text": "Switching the origin from x = 0 to x = +10 m changes which quantity for a moving cart?",
            "options": [
                "The cart's displacement over 2 s",
                "The cart's instantaneous position coordinate x(t)",
                "The cart's velocity v(t)",
                "The cart's acceleration a(t)",
            ],
            "correct_idx": 1,
            "explanation": "Shifting the origin shifts every position coordinate x(t), while differences like displacement, velocity, and acceleration remain unchanged.",
            "misconceptions": {
                "0": "Displacement is x2 - x1, so any constant origin shift cancels out.",
                "2": "Velocity is the rate of change of position, which is unaffected by a fixed origin shift.",
                "3": "Acceleration depends on velocity changes and is invariant under origin shifts.",
            },
        },
    ],
    "Trigonometry": [
        {
            "difficulty": 1,
            "text": "In a right triangle with hypotenuse H and acute angle theta, which expression gives the side opposite theta?",
            "options": ["H * cos(theta)", "H * sin(theta)", "H * tan(theta)", "H / sin(theta)"],
            "correct_idx": 1,
            "explanation": "Since sin(theta) = opposite / hypotenuse, the opposite side equals H * sin(theta).",
            "misconceptions": {
                "0": "Cosine gives the adjacent side, not the side opposite the angle.",
                "2": "Tangent relates opposite to adjacent rather than projecting the hypotenuse.",
                "3": "Dividing by sin(theta) solves for the hypotenuse when the opposite side is known.",
            },
        },
        {
            "difficulty": 2,
            "text": "A ramp rises 6 m vertically over a horizontal run of 8 m. What is the length of the ramp?",
            "options": ["14 m", "10 m", "2 m", "48 m"],
            "correct_idx": 1,
            "explanation": "By the Pythagorean theorem, hypotenuse = sqrt(6^2 + 8^2) = sqrt(36 + 64) = 10 m.",
            "misconceptions": {
                "0": "You added the legs directly instead of applying the Pythagorean theorem.",
                "2": "You subtracted the two perpendicular lengths.",
                "3": "You multiplied the vertical rise and horizontal run.",
            },
        },
        {
            "difficulty": 3,
            "text": "If a vector has x-component +5 and y-component -5, what angle does it make with the +x axis?",
            "options": ["45 degrees", "-45 degrees", "135 degrees", "90 degrees"],
            "correct_idx": 1,
            "explanation": "Positive x and negative y place the vector in Quadrant IV, giving atan2(-5, 5) = -45 degrees.",
            "misconceptions": {
                "0": "You ignored the negative sign on the y-component, placing the vector in Quadrant I.",
                "2": "135 degrees corresponds to negative x and positive y (Quadrant II).",
                "3": "90 degrees requires the x-component to be zero.",
            },
        },
    ],
    "Vectors": [
        {
            "difficulty": 1,
            "text": "Two perpendicular forces of 3 N east and 4 N north act on a block. What is the resultant magnitude?",
            "options": ["7 N", "1 N", "5 N", "12 N"],
            "correct_idx": 2,
            "explanation": "Perpendicular vectors combine by the Pythagorean theorem: sqrt(3^2 + 4^2) = 5 N.",
            "misconceptions": {
                "0": "You added vector magnitudes directly like scalars instead of accounting for their 90-degree angle.",
                "1": "You subtracted magnitudes as if the vectors pointed in opposite directions.",
                "3": "You multiplied the magnitudes rather than combining perpendicular components.",
            },
        },
        {
            "difficulty": 2,
            "text": "How do you graphically add vector A and vector B using the head-to-tail method?",
            "options": [
                "Place both tails together and connect their tips",
                "Place the tail of B at the head of A, then draw from A's tail to B's head",
                "Multiply their lengths and average their angles",
                "Place both heads together and connect their tails",
            ],
            "correct_idx": 1,
            "explanation": "In head-to-tail addition, B starts at A's tip and the resultant runs from A's tail to B's tip.",
            "misconceptions": {
                "0": "Connecting the tips when tails meet gives the difference A - B or B - A, not A + B.",
                "2": "Vector addition is geometric, not a product of lengths and average angles.",
                "3": "Placing both heads together reverses the geometric sum.",
            },
        },
        {
            "difficulty": 3,
            "text": "Three vectors of magnitudes 4, 4, and 8 lie along a line. Which arrangement yields a zero resultant?",
            "options": [
                "All three pointing in the same direction",
                "The two 4-unit vectors pointing east and the 8-unit vector pointing west",
                "One 4-unit vector east and the other two west",
                "It is impossible for three vectors to sum to zero",
            ],
            "correct_idx": 1,
            "explanation": "Two 4-unit vectors east total 8 units east, which cancels 8 units west to give zero.",
            "misconceptions": {
                "0": "Pointing the same way gives 16 units, not zero.",
                "2": "One 4-unit vector east against 12 units west leaves 8 units west.",
                "3": "Vectors whose components cancel along every axis sum to zero.",
            },
        },
    ],
    "Displacement": [
        {
            "difficulty": 1,
            "text": "A runner completes one full 400 m lap on an oval track and returns to the start. What is their net displacement?",
            "options": ["400 m", "200 m", "0 m", "800 m"],
            "correct_idx": 2,
            "explanation": "Displacement depends only on initial and final positions; returning to the start gives 0 m.",
            "misconceptions": {
                "0": "You reported total distance traveled rather than net change in position.",
                "1": "You took half the lap instead of comparing start and end positions.",
                "3": "You doubled the track length.",
            },
        },
        {
            "difficulty": 2,
            "text": "A hiker walks 6 m east, then 2 m west. What are the hiker's distance and displacement magnitude?",
            "options": [
                "Distance 4 m, displacement 8 m",
                "Distance 8 m, displacement 4 m",
                "Distance 8 m, displacement 8 m",
                "Distance 4 m, displacement 4 m",
            ],
            "correct_idx": 1,
            "explanation": "Total path length is 6 + 2 = 8 m, while net position change is 6 - 2 = 4 m east.",
            "misconceptions": {
                "0": "You swapped the definitions of distance and displacement.",
                "2": "You forgot to subtract the westward segment when finding net displacement.",
                "3": "You subtracted instead of adding when computing total distance traveled.",
            },
        },
        {
            "difficulty": 3,
            "text": "When is the magnitude of an object's displacement strictly equal to the distance it traveled?",
            "options": [
                "Whenever speed is constant",
                "Only when motion is along a straight line without reversing direction",
                "Whenever the object returns to its starting point",
                "Only when acceleration is zero",
            ],
            "correct_idx": 1,
            "explanation": "Distance equals displacement magnitude only for unidirectional straight-line motion; acceleration can still be non-zero along that line.",
            "misconceptions": {
                "0": "Constant speed on a curve still makes path length larger than straight-line displacement.",
                "2": "Returning to the start makes displacement zero while distance is positive.",
                "3": "An object can accelerate straight forward and still have distance equal to displacement.",
            },
        },
    ],
    "Vector Components": [
        {
            "difficulty": 1,
            "text": "A velocity vector of 10 m/s points 30 degrees above the horizontal. What is its horizontal component?",
            "options": ["10 * sin(30)", "10 * cos(30)", "10 * tan(30)", "10 / cos(30)"],
            "correct_idx": 1,
            "explanation": "The horizontal axis is adjacent to the 30-degree angle, so v_x = v * cos(30).",
            "misconceptions": {
                "0": "You swapped sine and cosine when projecting onto the adjacent horizontal axis.",
                "2": "You used tangent, which relates opposite to adjacent rather than projecting the hypotenuse.",
                "3": "You divided by cosine instead of multiplying magnitude by cos(theta).",
            },
        },
        {
            "difficulty": 2,
            "text": "A ball is launched at 20 m/s at 30 degrees above horizontal. What is its initial vertical velocity v_y?",
            "options": ["10 m/s", "17.3 m/s", "20 m/s", "40 m/s"],
            "correct_idx": 0,
            "explanation": "The vertical component is v_y = 20 * sin(30) = 20 * 0.5 = 10 m/s.",
            "misconceptions": {
                "1": "17.3 m/s is the horizontal component 20 * cos(30), not the vertical component.",
                "2": "20 m/s is the total launch speed, not its vertical projection.",
                "3": "You divided 20 by sin(30) instead of multiplying.",
            },
        },
        {
            "difficulty": 3,
            "text": "Two vectors have components A = (3, -2) and B = (-1, 6). What is the magnitude of A + B?",
            "options": ["sqrt(20)", "sqrt(40)", "6", "10"],
            "correct_idx": 0,
            "explanation": "Adding components gives R = (3 - 1, -2 + 6) = (2, 4), so |R| = sqrt(2^2 + 4^2) = sqrt(20).",
            "misconceptions": {
                "1": "You added the y-component magnitudes as 6 instead of subtracting 2 from 6.",
                "2": "You summed the components (2 + 4 = 6) directly instead of using the Pythagorean theorem.",
                "3": "You added the approximate magnitudes of A and B without accounting for direction.",
            },
        },
    ],
    "Velocity": [
        {
            "difficulty": 1,
            "text": "Why can the magnitude of average velocity never exceed average speed?",
            "options": [
                "Because displacement magnitude is always less than or equal to distance traveled",
                "Because time is larger for velocity than for speed",
                "Because velocity is always positive",
                "Because speed includes direction",
            ],
            "correct_idx": 0,
            "explanation": "Average velocity uses displacement while average speed uses distance, and |displacement| <= distance over the same time.",
            "misconceptions": {
                "1": "Both averages divide by the exact same elapsed time interval.",
                "2": "Velocity can be positive, negative, or zero depending on direction.",
                "3": "Velocity includes direction, whereas speed is a scalar magnitude.",
            },
        },
        {
            "difficulty": 2,
            "text": "A car drives around a circular bend at a steady 60 km/h. Is its velocity constant?",
            "options": [
                "Yes, because the speedometer stays at 60 km/h",
                "No, because the direction of motion is continuously changing",
                "Yes, because the car does not stop",
                "No, because speed is a vector",
            ],
            "correct_idx": 1,
            "explanation": "Velocity is a vector; even at constant speed, changing direction changes velocity.",
            "misconceptions": {
                "0": "You treated velocity as identical to speed and ignored changing direction.",
                "2": "Continuous motion does not imply constant velocity when direction changes.",
                "3": "Speed is a scalar; velocity is the vector quantity that changes.",
            },
        },
        {
            "difficulty": 3,
            "text": "A train travels 120 km east in 2 hours and 60 km west in 1 hour. What is its average velocity?",
            "options": ["60 km/h east", "20 km/h east", "50 km/h east", "20 km/h west"],
            "correct_idx": 1,
            "explanation": "Net displacement is 120 - 60 = 60 km east over 2 + 1 = 3 hours, giving 60 / 3 = 20 km/h east.",
            "misconceptions": {
                "0": "60 km/h is the average speed (180 km / 3 h), not the average velocity.",
                "2": "You averaged the two segment speeds (60 and 60) or miscalculated total displacement.",
                "3": "Eastward distance was larger, so the net displacement points east, not west.",
            },
        },
    ],
    "Acceleration": [
        {
            "difficulty": 1,
            "text": "A car moving east slows smoothly from 20 m/s to 8 m/s in 4 s. Which direction does acceleration point?",
            "options": ["East", "West", "North", "Zero"],
            "correct_idx": 1,
            "explanation": "Slowing down means acceleration points opposite to velocity, so it points west.",
            "misconceptions": {
                "0": "You assumed acceleration always points in the same direction as velocity.",
                "2": "A change in speed along an east-west line cannot produce perpendicular northward acceleration.",
                "3": "Because the car's speed changed, its acceleration is non-zero.",
            },
        },
        {
            "difficulty": 2,
            "text": "A cyclist accelerates from 4 m/s to 16 m/s in 3 s. What is the magnitude of average acceleration?",
            "options": ["4 m/s^2", "5.33 m/s^2", "12 m/s^2", "36 m/s^2"],
            "correct_idx": 0,
            "explanation": "a = (v - u) / t = (16 - 4) / 3 = 12 / 3 = 4 m/s^2.",
            "misconceptions": {
                "1": "You divided final velocity 16 m/s by 3 s instead of using the change in velocity.",
                "2": "12 m/s is the velocity change (v - u); you forgot to divide by 3 s.",
                "3": "You multiplied velocity change by time instead of dividing.",
            },
        },
        {
            "difficulty": 3,
            "text": "Can an object have zero speed at an instant while having non-zero acceleration?",
            "options": [
                "No, zero speed always means zero acceleration",
                "Yes, for example a ball at the peak of a vertical throw",
                "Only if no forces act on the object",
                "Only when moving at constant velocity",
            ],
            "correct_idx": 1,
            "explanation": "At the top of a vertical throw, instantaneous velocity is 0 while gravity still causes 9.8 m/s^2 downward acceleration.",
            "misconceptions": {
                "0": "Acceleration measures how velocity is changing, not the instantaneous speed value.",
                "2": "With no net force, acceleration is zero by Newton's laws.",
                "3": "Constant velocity means zero acceleration by definition.",
            },
        },
    ],
    "Kinematic Equations": [
        {
            "difficulty": 1,
            "text": "Which kinematic equation relates v, u, a, and displacement s without using time t?",
            "options": ["v = u + at", "s = ut + 0.5at^2", "v^2 = u^2 + 2as", "s = 0.5(u + v)t"],
            "correct_idx": 2,
            "explanation": "Eliminating t between v = u + at and s = ut + 0.5at^2 yields v^2 = u^2 + 2as.",
            "misconceptions": {
                "0": "v = u + at depends directly on time t and omits displacement s.",
                "1": "s = ut + 0.5at^2 requires time t.",
                "3": "s = 0.5(u + v)t requires time t.",
            },
        },
        {
            "difficulty": 2,
            "text": "An object starts from rest and accelerates uniformly at 4 m/s^2 for 3 s. How far does it travel?",
            "options": ["12 m", "18 m", "24 m", "36 m"],
            "correct_idx": 1,
            "explanation": "Using s = ut + 0.5at^2 with u = 0 gives 0.5 * 4 * 3^2 = 18 m.",
            "misconceptions": {
                "0": "You computed final speed v = at = 12 m/s instead of displacement.",
                "2": "You used s = 2at or forgot the 0.5 factor in 0.5at^2.",
                "3": "You omitted the 0.5 factor and computed 4 * 9 = 36 m.",
            },
        },
        {
            "difficulty": 3,
            "text": "A car traveling at 20 m/s brakes uniformly to a stop over 50 m. What is the magnitude of its deceleration?",
            "options": ["4 m/s^2", "2 m/s^2", "8 m/s^2", "0.4 m/s^2"],
            "correct_idx": 0,
            "explanation": "From v^2 = u^2 + 2as: 0 = 20^2 + 2a(50), so 100a = -400 and |a| = 4 m/s^2.",
            "misconceptions": {
                "1": "You used 2 * 50 = 100 but squared 20 incorrectly or halved the result.",
                "2": "You forgot the factor of 2 in 2as, computing 400 / 50 = 8.",
                "3": "You divided 20 by 50 without squaring the initial speed.",
            },
        },
    ],
    "Motion Graphs": [
        {
            "difficulty": 1,
            "text": "What physical quantity equals the slope of a position-versus-time (x-t) graph?",
            "options": [
                "Instantaneous acceleration",
                "Total distance",
                "Instantaneous velocity",
                "Net displacement",
            ],
            "correct_idx": 2,
            "explanation": "The tangent slope dx/dt on a position-time graph represents instantaneous velocity.",
            "misconceptions": {
                "0": "Acceleration is the slope of a velocity-time graph, not a position-time graph.",
                "1": "Total distance comes from path length, not the slope of x-t.",
                "3": "Net displacement is read from vertical change x2 - x1 on an x-t graph.",
            },
        },
        {
            "difficulty": 2,
            "text": "How do you determine net displacement between t1 and t2 from a velocity-time (v-t) graph?",
            "options": [
                "Find the slope of the v-t line",
                "Compute the signed area under the v-t curve",
                "Multiply the maximum velocity by t2",
                "Read the y-intercept",
            ],
            "correct_idx": 1,
            "explanation": "Displacement is the integral of velocity over time, which is the signed area under the v-t curve.",
            "misconceptions": {
                "0": "The slope of a v-t graph gives acceleration, not displacement.",
                "2": "Multiplying peak velocity by t2 overestimates displacement when velocity varies.",
                "3": "The y-intercept only tells you the initial velocity at t = 0.",
            },
        },
        {
            "difficulty": 3,
            "text": "On a v-t graph, a line drops linearly from +10 m/s at t = 0 to -10 m/s at t = 4 s. What is the net displacement?",
            "options": ["20 m", "0 m", "40 m", "-20 m"],
            "correct_idx": 1,
            "explanation": "From 0 to 2 s area is +10 m and from 2 to 4 s area is -10 m, so signed net displacement is 0 m.",
            "misconceptions": {
                "0": "20 m is the total distance (|10| + |-10|) rather than signed displacement.",
                "2": "You treated the velocity as a constant 10 m/s rectangle over 4 s.",
                "3": "You kept only the negative area after t = 2 s.",
            },
        },
    ],
    "Free Fall": [
        {
            "difficulty": 1,
            "text": "Neglecting air resistance near Earth, how does the free-fall acceleration of a 10 kg rock compare to a 1 kg rock?",
            "options": [
                "Ten times greater",
                "Both accelerate downward at the same 9.8 m/s^2",
                "Half as large",
                "Zero for the heavier rock",
            ],
            "correct_idx": 1,
            "explanation": "In ideal free fall, all objects share the same constant downward gravitational acceleration g = 9.8 m/s^2 regardless of mass.",
            "misconceptions": {
                "0": "Heavier objects feel more gravitational force, but greater inertia keeps acceleration equal to g.",
                "2": "Acceleration in free fall does not decrease with mass.",
                "3": "Gravity accelerates all masses downward at g.",
            },
        },
        {
            "difficulty": 2,
            "text": "A stone is thrown straight upward. At its highest point, what are its vertical velocity and acceleration?",
            "options": [
                "v = 0, a = 0",
                "v = 0, a = 9.8 m/s^2 downward",
                "v = 9.8 m/s, a = 0",
                "v = 0, a = 9.8 m/s^2 upward",
            ],
            "correct_idx": 1,
            "explanation": "At the peak the stone stops momentarily (v = 0) while gravity still accelerates it downward at 9.8 m/s^2.",
            "misconceptions": {
                "0": "You assumed acceleration vanishes whenever velocity passes through zero.",
                "2": "At the turnaround peak, vertical velocity must pass through zero.",
                "3": "Gravity always pulls downward, never upward.",
            },
        },
        {
            "difficulty": 3,
            "text": "A ball is dropped from rest (use g = 10 m/s^2). How far does it fall during the first 3 seconds?",
            "options": ["30 m", "45 m", "90 m", "15 m"],
            "correct_idx": 1,
            "explanation": "Using y = 0.5 * g * t^2 = 0.5 * 10 * 3^2 = 45 m.",
            "misconceptions": {
                "0": "30 m/s is its speed after 3 s (gt), not the distance fallen.",
                "2": "You forgot the 0.5 factor in 0.5gt^2.",
                "3": "You used 0.5 * g * t instead of squaring t.",
            },
        },
    ],
    "Projectile Motion": [
        {
            "difficulty": 1,
            "text": "Which launch angle produces the maximum horizontal range on level ground when air resistance is neglected?",
            "options": ["30 degrees", "45 degrees", "60 degrees", "90 degrees"],
            "correct_idx": 1,
            "explanation": "Horizontal range R = (v0^2 sin(2*theta)) / g is maximized when sin(2*theta) = 1, so theta = 45 degrees.",
            "misconceptions": {
                "0": "30 degrees gives a flatter trajectory with shorter flight time.",
                "2": "60 degrees gives higher flight but less horizontal speed, matching 30 degrees' range.",
                "3": "90 degrees launches straight up with zero horizontal range.",
            },
        },
        {
            "difficulty": 2,
            "text": "A ball is thrown horizontally from a cliff. Neglecting air resistance, how does its horizontal velocity behave?",
            "options": [
                "It increases at 9.8 m/s^2",
                "It decreases steadily until landing",
                "It remains constant throughout the flight",
                "It becomes zero at the midpoint",
            ],
            "correct_idx": 2,
            "explanation": "Horizontal and vertical motions are independent; with zero horizontal force (a_x = 0), horizontal velocity stays constant.",
            "misconceptions": {
                "0": "Gravity acts only vertically and does not accelerate horizontal motion.",
                "1": "You assumed horizontal velocity fades without air resistance or horizontal force.",
                "3": "Horizontal velocity never drops to zero during ideal projectile motion.",
            },
        },
        {
            "difficulty": 3,
            "text": "Two balls are released from the same height: A is dropped, B is launched horizontally at 15 m/s. Which hits level ground first?",
            "options": [
                "Ball A (dropped straight down)",
                "Ball B (launched horizontally)",
                "Both hit the ground at the same time",
                "It depends on their masses",
            ],
            "correct_idx": 2,
            "explanation": "Both start with zero vertical velocity (v_y0 = 0) and fall under the same vertical acceleration g, so flight time is identical.",
            "misconceptions": {
                "0": "A longer horizontal path does not delay vertical fall because vertical motion is independent.",
                "1": "Higher horizontal speed does not pull the ball downward any faster.",
                "3": "Free-fall time under gravity is independent of mass.",
            },
        },
    ],
    "Relative Velocity": [
        {
            "difficulty": 1,
            "text": "Train A travels east at 60 km/h and Train B travels east at 40 km/h. What is Train A's velocity relative to Train B?",
            "options": ["100 km/h east", "20 km/h east", "20 km/h west", "40 km/h east"],
            "correct_idx": 1,
            "explanation": "v_A|B = v_A - v_B = 60 - 40 = 20 km/h east.",
            "misconceptions": {
                "0": "You added the speeds as if the trains were approaching in opposite directions.",
                "2": "You reversed the subtraction order (v_B - v_A).",
                "3": "You reported Train B's ground velocity rather than the relative difference.",
            },
        },
        {
            "difficulty": 2,
            "text": "Why do vertical raindrops appear tilted toward a person walking briskly forward?",
            "options": [
                "Gravity pulls rain sideways near people",
                "Relative to the walker, the rain gains a backward horizontal velocity component",
                "Walking slows down vertical rain speed to zero",
                "Raindrops always fall at 45 degrees",
            ],
            "correct_idx": 1,
            "explanation": "By v_rain|person = v_rain - v_person, subtracting forward walking velocity gives the rain a backward horizontal component.",
            "misconceptions": {
                "0": "Gravity acts strictly vertically on the raindrops.",
                "2": "Walking forward changes the horizontal relative component, not the vertical downward fall.",
                "3": "The apparent angle depends on both walking speed and raindrop fall speed.",
            },
        },
        {
            "difficulty": 3,
            "text": "A swimmer heads straight north at 3 m/s across a river flowing east at 4 m/s. What is the swimmer's speed relative to the bank?",
            "options": ["7 m/s", "1 m/s", "5 m/s", "3.5 m/s"],
            "correct_idx": 2,
            "explanation": "The perpendicular velocity vectors combine via Pythagoras: sqrt(3^2 + 4^2) = 5 m/s.",
            "misconceptions": {
                "0": "You added the perpendicular speeds as scalars instead of vector components.",
                "1": "You subtracted the speeds as if swimming directly upstream.",
                "3": "You averaged the two speeds rather than finding the vector resultant.",
            },
        },
    ],
}

