"""Original Christmas illustration; Python standard library, deterministic RGB PNG."""
import math
import os
from pathlib import Path
import struct
import zlib

SCALE = 2
SIZE = 1024
W = SIZE * SCALE
ROWS = [bytearray(W * 3) for _ in range(W)]
BLENDS = {}


def rgb(color):
    if isinstance(color, str):
        return tuple(bytes.fromhex(color.lstrip('#')))
    return color


def span(y, left, right, color, alpha=255):
    left, right = max(0, left), min(W, right)
    if not 0 <= y < W or right <= left:
        return
    row = ROWS[y]
    start, stop = left * 3, right * 3
    if alpha == 255:
        row[start:stop] = bytes(color) * (right - left)
    else:
        key = (*color, alpha)
        if key not in BLENDS:
            BLENDS[key] = tuple(bytes((v * (255 - alpha) + c * alpha + 127) // 255
                                     for v in range(256)) for c in color)
        for c, table in enumerate(BLENDS[key]):
            row[start+c:stop:3] = row[start+c:stop:3].translate(table)


def rect(x, y, width, height, color, alpha=255):
    color = rgb(color)
    for yy in range(max(0, math.ceil(y*SCALE)), min(W, math.ceil((y+height)*SCALE))):
        span(yy, math.ceil(x*SCALE), math.ceil((x+width)*SCALE), color, alpha)


def ellipse(x, y, rx, ry, color, alpha=255):
    color = rgb(color)
    x, y, rx, ry = x*SCALE, y*SCALE, rx*SCALE, ry*SCALE
    if rx <= 0 or ry <= 0:
        return
    for yy in range(max(0, math.ceil(y-ry-.5)), min(W, math.ceil(y+ry-.5))):
        dy = (yy+.5-y)/ry
        extent = rx * math.sqrt(max(0, 1-dy*dy))
        span(yy, math.ceil(x-extent-.5), math.ceil(x+extent-.5), color, alpha)


def poly(points, color, alpha=255):
    points = [(x*SCALE, y*SCALE) for x, y in points]
    color = rgb(color)
    low = max(0, math.ceil(min(y for _, y in points)-.5))
    high = min(W, math.ceil(max(y for _, y in points)-.5))
    edges = list(zip(points, points[1:] + points[:1]))
    for yy in range(low, high):
        scan = yy + .5
        hits = sorted(x1 + (scan-y1)*(x2-x1)/(y2-y1)
                      for (x1, y1), (x2, y2) in edges
                      if min(y1, y2) <= scan < max(y1, y2))
        for left, right in zip(hits[::2], hits[1::2]):
            span(yy, math.ceil(left-.5), math.ceil(right-.5), color, alpha)


def line(points, width, color, alpha=255):
    radius = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        length = math.hypot(x2-x1, y2-y1)
        if not length:
            continue
        dx, dy = -(y2-y1)*radius/length, (x2-x1)*radius/length
        poly([(x1+dx, y1+dy), (x2+dx, y2+dy),
              (x2-dx, y2-dy), (x1-dx, y1-dy)], color, alpha)
    for x, y in points:
        ellipse(x, y, radius, radius, color, alpha)


def curve(points, width, color, alpha=255):
    """Cubic Bezier, sampled in logical pixels before thick-line rasterization."""
    a, b, c, d = points
    samples = []
    for i in range(33):
        t = i/32
        u = 1-t
        samples.append((u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0],
                        u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1]))
    line(samples, width, color, alpha)


def shade(x, y, rx, ry, base, light):
    """Small nested flat bands give soft form shading without a pixel shader."""
    base, light = rgb(base), rgb(light)
    ellipse(x, y, rx, ry, base)
    for i in range(1, 15):
        t = i/15
        color = tuple(round(a+(b-a)*t) for a, b in zip(base, light))
        ellipse(x-rx*.12*t, y-ry*.14*t, rx*(1-.26*t), ry*(1-.2*t), color)


def star(x, y, radius, color):
    poly([(x+math.sin(i*math.pi/5)*(radius if i%2 == 0 else radius*.43),
           y-math.cos(i*math.pi/5)*(radius if i%2 == 0 else radius*.43))
          for i in range(10)], color)


def bone(a, b, width=12):
    line([a, b], width+5, '#73533d')
    line([a, b], width, '#fff1cf')
    angle = math.atan2(b[1]-a[1], b[0]-a[0])
    for x, y in (a, b):
        for side in (-1, 1):
            xx = x + math.sin(angle)*width*.36*side
            yy = y - math.cos(angle)*width*.36*side
            ellipse(xx, yy, width*.64+2, width*.64+2, '#73533d')
            ellipse(xx, yy-1, width*.64, width*.64, '#fff6df')


def pawprint(x, y, scale=1, angle=0):
    def point(dx, dy):
        return (x+scale*(dx*math.cos(angle)-dy*math.sin(angle)),
                y+scale*(dx*math.sin(angle)+dy*math.cos(angle)))
    xx, yy = point(0, 5)
    ellipse(xx, yy, 12*scale, 10*scale, '#75422a')
    for dx, dy in [(-13, -7), (-5, -15), (6, -14), (15, -5)]:
        xx, yy = point(dx, dy)
        ellipse(xx, yy, 4.5*scale, 5.5*scale, '#75422a')
    xx, yy = point(-3, 2)
    ellipse(xx, yy, 5*scale, 2*scale, '#b07c47')


FONT = {
    'I': ['111', '010', '010', '010', '111'],
    'T': ['11111', '00100', '00100', '00100', '00100'],
    'W': ['10001', '10001', '10101', '10101', '01010'],
    'A': ['01110', '10001', '11111', '10001', '10001'],
    'S': ['01111', '10000', '01110', '00001', '11110'],
    'H': ['10001', '10001', '11111', '10001', '10001'],
    'E': ['11111', '10000', '11110', '10000', '11111'],
    'C': ['01111', '10000', '10000', '10000', '01111'],
    '.': ['0', '0', '0', '0', '1'],
    ' ': ['00']*5,
}


def caption(text, center, y, pixel=6):
    width = sum((len(FONT[ch][0])+1)*pixel for ch in text)-pixel
    x = center-width/2
    for ch in text:
        for row, bits in enumerate(FONT[ch]):
            for column, bit in enumerate(bits):
                if bit == '1':
                    rect(x+column*pixel, y+row*pixel, pixel, pixel, '#29473c')
        x += (len(FONT[ch][0])+1)*pixel


def draw():
    # Room: broad quiet fields keep the joke readable in a small square.
    for y in range(W):
        t = min(1, y/(690*SCALE))
        color = tuple(round(a+(b-a)*t) for a, b in zip((254, 240, 211), (231, 207, 164)))
        ROWS[y][:] = bytes(color)*W
    rect(0, 494, 1024, 221, '#214d40')
    rect(0, 494, 1024, 12, '#ab965f')
    rect(0, 509, 1024, 4, '#17392f')
    for x in range(20, 1024, 116):
        rect(x, 534, 90, 149, '#285749')
        rect(x, 534, 90, 3, '#386754')
        rect(x, 534, 3, 149, '#193e34')
    rect(0, 699, 1024, 20, '#163c32')
    rect(0, 719, 1024, 305, '#b77850')
    for y in (768, 829, 901, 982):
        line([(0, y), (1024, y)], 2, '#8d593e')
        line([(0, y+3), (1024, y+3)], 1, '#d99768')
    for x, y in [(95,719), (770,719), (570,770), (190,831), (870,831), (430,903)]:
        line([(x, y), (x-24, y+57)], 2, '#8d593e')
    # Night window, restrained snow and a golden frame.
    rect(579, 141, 291, 335, '#bb9968')
    rect(589, 150, 272, 315, '#244859')
    rect(597, 158, 256, 298, '#193744')
    ellipse(800, 213, 27, 27, '#fff0bf')
    ellipse(809, 205, 27, 27, '#193744')
    for x, y, r in [(618,187,3), (677,207,2), (745,171,3), (834,277,3),
                    (654,284,4), (735,323,3), (621,396,3), (806,413,4),
                    (693,440,2), (781,279,2), (843,365,2)]:
        ellipse(x, y, r, r, '#d4e6dd')
    poly([(597,438), (653,414), (709,433), (775,419), (853,441), (853,456), (597,456)], '#adc9c4')
    rect(717, 150, 11, 316, '#c5aa76')
    rect(590, 302, 272, 10, '#c5aa76')
    rect(570, 466, 308, 13, '#dfbd85')
    # Garland and warm lamps.
    curve([(0,49), (302,144), (687,124), (1024,36)], 7, '#365f45')
    for i in range(13):
        t = i/12
        x = 18+988*t
        y = 50+62*math.sin(math.pi*t)
        line([(x,y), (x,y+14)], 3, '#395b40')
        ellipse(x, y+21, 14, 18, '#ffe7a4', 30)
        ellipse(x, y+21, 7, 10, '#e2ab4d')
        ellipse(x-1, y+19, 4, 7, '#fff2b3')
    # Tree peeks in from the edge, behind dinner.
    rect(956, 563, 24, 150, '#74513b')
    for points, color in [([(966,224),(890,393),(1019,393)], '#2a6450'),
                          ([(965,302),(869,484),(1051,484)], '#205440'),
                          ([(963,407),(847,618),(1082,618)], '#174836')]:
        poly(points, color)
    for y, x1, x2 in [(375,913,994), (455,891,1010), (551,879,1040)]:
        curve([(x1,y), (x1+30,y+28), (x2-25,y+25), (x2,y)], 5, '#ccad60')
    star(966, 230, 29, '#edc76d')
    for x, y, color in [(950,344,'#c24a40'), (991,409,'#e3b85d'), (912,450,'#d76a48'),
                         (966,509,'#bf3437'), (888,569,'#dfb354'), (1012,575,'#c5433f')]:
        ellipse(x,y,12,14,'#123c2d')
        ellipse(x,y-2,11,12,color)
        ellipse(x-3,y-6,3,4,'#ffe7ac',155)
        rect(x-3,y-17,6,5,'#d5b96c')
    # Floor shadows; chair is drawn in front of table legs below.
    ellipse(352, 858, 235, 35, '#533d2d', 55)
    ellipse(802, 901, 207, 30, '#533d2d', 50)
    # Table legs, cloth hangs off its left edge, trailing toward the culprit.
    poly([(684,690),(713,690),(724,918),(706,918)], '#573a2c')
    poly([(951,687),(973,685),(988,909),(970,909)], '#573a2c')
    ellipse(812, 671, 243, 48, '#66402f')
    rect(586, 650, 438, 35, '#85563b')
    ellipse(809, 648, 239, 68, '#d79b65')
    poly([(618,600),(960,600),(1017,643),(974,705),(650,698),(610,797),
          (546,845),(527,816),(567,724),(568,662)], '#e4ddc5')
    poly([(620,607),(953,608),(995,642),(958,678),(644,672),(604,783),
          (558,817),(579,724),(580,658)], '#fff7e2')
    line([(589,675),(570,761),(553,802)], 4, '#d1c6a9')
    line([(645,679),(625,739),(610,783)], 3, '#c8b99a')
    line([(670,690),(911,696)], 4, '#c0323a')
    line([(590,720),(572,782)], 4, '#c0323a')
    # Sideways chair: one seat, rectangular slatted back, four parallel legs.
    # Each leg starts at a different seat corner, never at an arbitrary hub.
    seat = [(858,820), (883,843), (905,819), (880,796)]
    for x, y in seat:
        line([(x,y), (x-66,y+12)], 14, '#5b3529')
        line([(x-3,y-2), (x-64,y+9)], 5, '#c38a55')
    # Backrest side rails run rightwards from the back edge of the seat.
    line([(883,843), (983,861)], 13, '#5b3529')
    line([(905,819), (1005,837)], 13, '#5b3529')
    for dx in (35, 65, 100):
        dy = dx*.18
        line([(883+dx,843+dy), (905+dx,819+dy)], 11, '#885735')
        line([(885+dx,840+dy), (902+dx,821+dy)], 4, '#d09a63')
    poly(seat, '#5b3529')
    poly([(862,819), (883,837), (899,819), (880,802)], '#bd8751')
    line([(869,818), (884,830)], 3, '#dfad71')
    # Red wine and toppled glass: stem lies diagonal, bowl on its side.
    ellipse(957, 646, 57, 17, '#962e39')
    ellipse(974, 648, 23, 7, '#bc4750')
    ellipse(922, 619, 29, 21, '#63877f')
    ellipse(922, 616, 26, 18, '#d3ded1')
    ellipse(921, 619, 20, 12, '#ad4b51')
    curve([(903,609),(924,601),(942,610),(944,621)], 3, '#fff9dc')
    line([(943,625),(977,600)], 4, '#c5dacb')
    line([(966,587),(990,614)], 4, '#c5dacb')
    # Serving platter, huge picked-clean carcass. Bones have dark separators.
    ellipse(759, 647, 162, 46, '#476151')
    ellipse(759, 641, 162, 43, '#e9e3cb')
    ellipse(759, 638, 147, 33, '#b7c4af')
    ellipse(759, 638, 137, 26, '#f7efd9')
    ellipse(762, 641, 105, 18, '#75432b')
    ellipse(756, 637, 87, 11, '#8e5934')
    # Rib cage silhouette: no remaining roast, only exposed ivory skeleton.
    for i in range(6):
        x = 681+i*29
        y = 570-i*1.8
        curve([(x,y),(x-23,y+14),(x-20,627),(x+3,639)], 13, '#79583c')
        curve([(x,y),(x-23,y+14),(x-20,624),(x+3,635)], 8, '#fff3d7')
        curve([(x,y),(x+27,y+9),(x+31,618),(x+17,634)], 12, '#79583c')
        curve([(x,y),(x+27,y+9),(x+31,615),(x+17,630)], 7, '#fff7e1')
    line([(665,576),(700,566),(746,561),(793,558),(840,558),(865,569)], 18, '#735239')
    line([(665,572),(700,562),(746,557),(793,554),(840,554),(865,565)], 11, '#fff1d2')
    for x, y in [(683,566),(715,559),(747,556),(779,554),(813,553),(842,555)]:
        ellipse(x,y,8,8,'#fff6df')
        line([(x-1,y-9),(x-1,y-14)], 5, '#fff2d6')
    bone((673,610),(633,636),10)
    bone((848,611),(892,633),10)
    # A fallen drumstick joint on the empty platter.
    ellipse(636, 644, 13, 6, '#a25e33')
    # Compact pudding sits on the tabletop, clear of frame and carcass.
    ellipse(934, 597, 54, 13, '#cbbb93')
    ellipse(934, 593, 52, 12, '#fff0cc')
    poly([(889,587),(896,555),(913,538),(940,535),(959,545),(980,576),(981,588)], '#593629')
    ellipse(935, 560, 40, 25, '#68402e')
    poly([(895,560),(907,542),(929,535),(951,539),(967,553),(960,561),
          (950,557),(945,573),(934,564),(924,568),(918,557),(907,564)], '#fff3d8')
    # Wide scalloped bite exposes golden crumb on the unobstructed right face.
    poly([(946,555),(987,564),(989,590),(952,589),(941,581),(949,573),(941,565)], '#d4a565')
    for x,y in [(957,564),(967,574),(956,583),(974,585),(949,575)]:
        ellipse(x,y,2.5,2,'#704132')
    poly([(923,538),(910,530),(912,523),(926,529),(933,523),(931,537)], '#2f6542')
    ellipse(932, 536, 4, 4, '#b32f3b')
    ellipse(939, 536, 4, 4, '#c94643')
    # Gravy boat overturned at the edge, stream connects table and pawprints.
    ellipse(635, 686, 56, 18, '#754128')
    ellipse(618, 686, 33, 9, '#aa7442')
    curve([(617,683),(611,736),(642,759),(620,787)], 16, '#754128')
    curve([(614,687),(613,721),(626,750),(623,763)], 4, '#c38b51')
    ellipse(622, 790, 43, 13, '#754128')
    ellipse(615, 787, 20, 4, '#bd8953')
    line([(643,662),(676,634)], 13, '#707f69')
    line([(643,659),(676,631)], 8, '#fff2d4')
    poly([(598,646),(634,632),(669,655),(645,683),(618,678),(609,661),(590,663)], '#7b8973')
    poly([(599,641),(633,628),(664,650),(644,675),(620,672),(610,654),(590,658)], '#fff2d6')
    ellipse(610, 652, 15, 9, '#794831')
    line([(624,670),(645,674)], 3, '#d4c5a7')
    # Scattered vegetables and popped crackers; mostly outside the hero's face.
    for x,y in [(675,676),(811,687),(564,864),(944,741),(789,870)]:
        shade(x,y,12,11,'#395c32','#88a85a')
        curve([(x-6,y-5),(x+3,y-6),(x-5,y+6),(x+5,y+6)], 2, '#b0bc71')
    for x,y in [(711,681),(838,668),(653,852),(966,822)]:
        shade(x,y,16,12,'#a66b36','#e9bc67')
        ellipse(x+5,y-2,3,2,'#9c5e32')
    for x,y,angle in [(763,713,.2),(1001,703,-.5)]:
        poly([(x-32,y-10),(x-17,y-7),(x-15,y+8),(x-34,y+14),(x-29,y+2)], '#d74749')
        poly([(x-13,y-9),(x+13,y-5),(x+12,y+11),(x-15,y+7)], '#bd333d')
        poly([(x+17,y-5),(x+34,y-10),(x+28,y+3),(x+35,y+16),(x+16,y+10)], '#d74749')
        line([(x-6,y-7),(x-7,y+9)], 4, '#efcb78')
    line([(785,737),(803,744),(791,751),(811,758)], 3, '#f4d495')
    # Fallen paper crown and baubles.
    poly([(774,901),(766,867),(786,880),(797,860),(812,879),(829,862),
          (836,895),(812,906)], '#edbf59')
    poly([(774,901),(812,906),(836,895),(833,885),(808,896),(772,891)], '#ba8739')
    for x,y,color in [(96,879,'#c43c43'), (926,918,'#bb3842')]:
        ellipse(x+2,y+14,18,5,'#754b35',80)
        shade(x,y,16,17,color,'#ed8670')
        rect(x-4,y-22,8,6,'#dfc17a')
        ellipse(x-5,y-6,4,5,'#ffe1b1')
    # Neat curled tail, betrayed by tangled gold tinsel.
    curve([(229,753),(115,706),(81,809),(170,830)], 54, '#7d4b2b')
    curve([(229,747),(119,715),(94,804),(171,818)], 43, '#c38b45')
    curve([(172,818),(217,828),(227,779),(194,784)], 33, '#dca550')
    curve([(151,767),(126,789),(193,795),(181,824)], 8, '#d6c183')
    for i in range(15):
        x=135+i*3.4
        y=784+19*math.sin(i*.33)
        line([(x-5,y-7),(x+5,y+6)], 2, '#fff0b4')
    # Sitting body, cream chest, neat feet.
    ellipse(326, 702, 151, 153, '#7d4b2c')
    shade(326,695,143,151,'#bd813b','#dfa751')
    ellipse(332, 677, 84, 109, '#f8dfaa')
    ellipse(332, 658, 67, 88, '#ffe9bd')
    poly([(277,587),(303,620),(326,608),(351,630),(380,596),(355,578)], '#ffe9bd')
    ellipse(230, 783, 54, 59, '#bc813c')
    ellipse(413, 784, 51, 59, '#bf853e')
    ellipse(234, 834, 58, 23, '#805032')
    ellipse(234, 828, 57, 23, '#d69d50')
    ellipse(408, 835, 59, 23, '#805032')
    ellipse(408, 829, 57, 23, '#d69d50')
    for x in (214,232,391,409):
        line([(x,829),(x-1,841)], 2, '#9f6b36')
    # Discreet stolen bone tucked behind flank, visible enough to betray him.
    bone((436,736),(480,777),13)
    ellipse(445, 729, 22, 29, '#c48b43')
    line([(440,727),(455,740)], 3, '#9b6735')
    # One front leg planted directly in the evidence.
    curve([(288,677),(277,718),(285,778),(286,824)], 47, '#976032')
    curve([(285,678),(278,729),(286,779),(286,819)], 38, '#efbd6c')
    ellipse(287, 842, 62, 18, '#754128')
    ellipse(281, 839, 43, 9, '#ac7441')
    ellipse(288, 824, 35, 23, '#f0c476')
    poly([(255,830),(267,832),(273,826),(281,835),(292,831),(302,836),(321,830),
          (321,841),(260,843)], '#805033')
    for x in (276,289,303):
        line([(x,818),(x,829)], 2, '#a87840')
    # Raised forepaw: palm up, little shrug, distinct from body silhouette.
    curve([(391,665),(429,719),(467,710),(481,668)], 42, '#88532e')
    curve([(391,663),(432,709),(457,704),(476,667)], 32, '#e2ac5c')
    ellipse(483, 648, 34, 32, '#8b562f')
    ellipse(481, 643, 32, 29, '#edbd6d')
    for x,y in [(460,626),(477,620),(493,624),(504,637)]:
        ellipse(x,y,9,12,'#f7d38f')
    ellipse(481,648,13,10,'#ad7444')
    for x,y in [(465,633),(479,629),(492,633)]:
        ellipse(x,y,4,5,'#ad7444')
    # Head: broad, chunky, pinned-back floppy ears.
    ellipse(317, 435, 164, 159, '#7f4e30')
    shade(318,429,156,153,'#c58b41','#e7b15e')
    curve([(192,374),(129,414),(140,491),(187,529)], 63, '#7b482b')
    curve([(186,381),(144,430),(156,485),(187,512)], 43, '#a76a33')
    curve([(446,373),(498,419),(494,496),(455,526)], 58, '#78462a')
    curve([(452,385),(482,433),(479,485),(453,509)], 38, '#a66b32')
    line([(166,444),(175,478)], 4, '#ba8041')
    line([(477,441),(467,477)], 4, '#ba8041')
    # Brow mask and worried brows, inner ends raised.
    ellipse(269,402,56,64,'#eec17a')
    ellipse(373,402,56,64,'#eec17a')
    curve([(225,347),(237,329),(270,327),(283,339)], 9, '#71452e')
    curve([(347,339),(366,320),(399,326),(414,345)], 9, '#71452e')
    # Leftward pupils leave conspicuous white toward the incriminating dinner.
    for x in (268,373):
        ellipse(x,408,45,53,'#8d5b38')
        ellipse(x,404,42,50,'#fff9e9')
        ellipse(x-19,408,19,26,'#725239')
        ellipse(x-23,408,13,22,'#263c36')
        ellipse(x-28,396,5,7,'#ffffff')
        ellipse(x-18,417,2.5,3,'#e9d8ab')
    # Faint hot cheeks, pale broad muzzle, tiny tight closed mouth.
    ellipse(226,476,25,13,'#c96753',80)
    ellipse(415,476,25,13,'#c96753',80)
    ellipse(320,486,83,48,'#c68a43')
    ellipse(316,481,80,46,'#f6d99e')
    ellipse(287,481,42,31,'#ffe5b5')
    ellipse(345,481,42,31,'#ffe5b5')
    # Gravy leaves a huge incriminating moustache and drip, but mouth stays shut.
    poly([(344,472),(360,470),(369,479),(389,477),(398,488),(387,499),
          (376,497),(375,518),(365,522),(358,504),(345,501),(335,486)], '#87502e')
    ellipse(386,487,9,6,'#aa713c')
    ellipse(369,504,3,10,'#a87541')
    ellipse(316,464,28,17,'#483c30')
    ellipse(309,458,11,4,'#81705a')
    line([(316,480),(316,497)], 4, '#68472f')
    curve([(299,506),(309,500),(324,502),(332,506)], 4, '#64432e')
    for x,y in [(272,482),(283,491),(359,481)]:
        ellipse(x,y,2,2,'#9c743e')
    # One small nervous sweat drop, not a speech bubble.
    poly([(435,357),(425,377),(440,380)], '#84b7b8')
    ellipse(434,378,8,10,'#84b7b8')
    ellipse(432,377,2,5,'#d5efdf')
    # Tinsel scarf drapes like an accidental guilty medal.
    curve([(213,548),(252,592),(376,607),(424,550)], 18, '#71806b')
    curve([(213,545),(252,586),(376,601),(424,547)], 11, '#dbce98')
    for i in range(42):
        t=i/41
        x=214+209*t
        y=547+43*math.sin(math.pi*t)
        line([(x-4,y-8),(x+4,y+8)], 2, '#fff2bc' if i%2 else '#b2b99a')
    star(331,592,13,'#f1d077')
    # Santa hat: floppy cranberry cone, cream brim tilted, low pompom.
    poly([(186,315),(211,239),(284,199),(357,205),(412,231),(459,299),
          (439,326),(403,275),(366,271),(366,315)], '#86323a')
    poly([(195,304),(218,245),(287,209),(349,215),(402,239),(448,302),
          (437,311),(395,265),(351,263),(348,307)], '#c63c43')
    curve([(223,270),(259,231),(309,220),(341,228)], 13, '#e15955')
    curve([(343,235),(359,245),(364,266),(359,279)], 4, '#a82e38')
    line([(195,317),(361,299)], 43, '#cbbb91')
    line([(194,310),(360,292)], 36, '#fff0d1')
    for i in range(13):
        ellipse(191+i*14,309-i*1.5,13,18,'#fff4db')
    ellipse(452,320,30,31,'#c8ba94')
    ellipse(449,315,29,29,'#fff1d1')
    for x,y in [(433,304),(444,291),(462,299),(475,316),(459,335),(435,331)]:
        ellipse(x,y,11,11,'#fff4db')
    # Trail crosses open floor: dinner, prints, gravy-soaked planted paw.
    for x,y,s,a in [(603,811,.76,-.7),(556,837,.85,-.85),
                     (505,861,.88,-.9),(448,876,.95,-1.15),(372,866,.87,-1.4)]:
        pawprint(x,y,s,a)
    # Place card: only words anywhere in the artwork.
    poly([(201,953),(221,911),(810,911),(829,959)], '#6c4b33',90)
    poly([(213,949),(230,902),(798,902),(813,949)], '#d5c09a')
    poly([(213,949),(230,902),(789,902),(789,949)], '#fff2d4')
    line([(228,909),(781,909)], 2, '#d2b270')
    caption('IT WAS THE CAT.', 505, 913, 7)


def encode():
    # Exact 2x2 box average; iterate 3 MiB output channels, not 12 MiB source pixels.
    scanlines = bytearray()
    for y in range(0, W, 2):
        a, b = ROWS[y], ROWS[y+1]
        out = bytearray(SIZE*3)
        for channel in range(3):
            out[channel::3] = bytes((p+q+r+s+2)//4 for p,q,r,s in
                                    zip(a[channel::6], a[channel+3::6],
                                        b[channel::6], b[channel+3::6]))
        scanlines.append(0)
        scanlines.extend(out)

    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data)&0xffffffff)

    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(scanlines, 9)) + chunk(b'IEND', b''))


def main():
    draw()
    output = Path(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output'))
    output.mkdir(parents=True, exist_ok=True)
    path = output / 'entry.png'
    path.write_bytes(encode())
    path.chmod(0o644)


if __name__ == '__main__':
    main()
