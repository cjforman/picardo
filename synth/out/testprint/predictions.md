# Test print 1: predictions (written before printing)

Made by `python -m synth.testprint all`. Model grades: cups S (standard lip-valve physics, never tested here), side tube S for the tube's acoustics and X for what the jet does with it.

## Cup mouthpieces on the v3 body

Impedance peaks seen from the lips (the notes the lips can lock to), first four, by fingering. Peak height in dB re the rim's characteristic impedance: higher means an easier slot.

### Cup 'small': rim 13.0 mm, cup 0.45 cm3 (6.0 mm deep), throat 3.6 x 4.0 mm, backbore 24.0 mm; popping frequency 2398 Hz

On section_A+body:

| fingering | mode 1 | mode 2 | mode 3 | mode 4 |
|---|---|---|---|---|
| D5 | 321 Hz E4-46c (33) | 957 Hz A#5+45c (30) | 1586 Hz G6+20c (33) | 2158 Hz C#7-47c (41) |
| E5 | 364 Hz F#4-28c (34) | 1078 Hz C#6-48c (32) | 1762 Hz A6+2c (36) | 2302 Hz D7-36c (43) |
| F#5 | 412 Hz G#4-12c (34) | 1219 Hz D#6-36c (33) | 1958 Hz B6-15c (39) | 2432 Hz D#7-40c (41) |
| G5 | 440 Hz A4-2c (35) | 1295 Hz E6-31c (35) | 2050 Hz C7-36c (41) | 2474 Hz D#7-10c (39) |
| A5 | 500 Hz B4+20c (36) | 1461 Hz F#6-22c (36) | 2214 Hz C#7-2c (42) | 2496 Hz D#7+5c (33) |
| B5 | 568 Hz C#5+44c (36) | 1643 Hz G#6-19c (38) | 2328 Hz D7-16c (40) | 2502 Hz D#7+9c (37) |
| C#6 | 648 Hz E5-28c (37) | 1828 Hz A#6-35c (41) | 2362 Hz D7+9c (33) | 2550 Hz D#7+42c (41) |

On body:

| fingering | mode 1 | mode 2 | mode 3 | mode 4 |
|---|---|---|---|---|
| D5 | 438 Hz A4-6c (34) | 1307 Hz E6-15c (34) | 2094 Hz C7+1c (42) | 2609 Hz E7-18c (44) |
| E5 | 522 Hz C5-2c (36) | 1525 Hz G6-48c (37) | 2282 Hz C#7+50c (44) | 2744 Hz F7-31c (38) |
| F#5 | 629 Hz D#5+19c (37) | 1788 Hz A6+27c (40) | 2438 Hz D#7-36c (42) | 2766 Hz F7-17c (35) |
| G5 | 694 Hz F5-12c (38) | 1921 Hz B6-48c (42) | 2484 Hz D#7-3c (39) | 2776 Hz F7-11c (37) |
| A5 | 853 Hz G#5+46c (39) | 2162 Hz C#7-43c (43) | 2504 Hz D#7+11c (34) | 2912 Hz F#7-29c (36) |
| B5 | 1068 Hz C6+35c (41) | 2318 Hz D7-24c (41) | 2514 Hz D#7+18c (38) |
| C#6 | 1356 Hz E6+48c (43) | 2360 Hz D7+7c (34) | 2578 Hz E7-40c (42) |

Lip glide 150 to 1800 Hz at 3.5 kPa, D fingering, on section A: slot at 146-146 Hz (D3-4c) for lips 154-158 Hz; glide 152 to 211 Hz (D#3-36c to G#3+27c) for lips 159-276 Hz; slot at 229-234 Hz (A#3+10c) for lips 286-299 Hz; glide 246 to 328 Hz (B3-6c to E4-8c) for lips 306-849 Hz; glide 885 to 955 Hz (A5+9c to A#5+42c) for lips 881-1630 Hz; slot at 1541-1553 Hz (G6-17c) for lips 1681-1778 Hz. (lips_glide_small.wav)

### Cup 'wide': rim 16.0 mm, cup 0.95 cm3 (8.0 mm deep), throat 4.4 x 4.0 mm, backbore 20.0 mm; popping frequency 1979 Hz

On section_A+body:

| fingering | mode 1 | mode 2 | mode 3 | mode 4 |
|---|---|---|---|---|
| D5 | 318 Hz D#4+38c (37) | 944 Hz A#5+22c (35) | 1546 Hz G6-24c (38) | 2037 Hz C7-47c (43) |
| E5 | 360 Hz F#4-47c (38) | 1062 Hz C6+25c (36) | 1700 Hz G#6+40c (41) | 2168 Hz C#7-39c (42) |
| F#5 | 408 Hz G#4-33c (38) | 1194 Hz D6+28c (38) | 1861 Hz A#6-3c (43) | 2321 Hz D7-21c (38) |
| G5 | 434 Hz A4-24c (39) | 1264 Hz D#6+28c (39) | 1934 Hz B6-37c (44) | 2392 Hz D7+31c (35) |
| A5 | 492 Hz B4-8c (39) | 1416 Hz F6+23c (41) | 2070 Hz C7-20c (44) | 2464 Hz D#7-18c (26) |
| B5 | 558 Hz C#5+11c (40) | 1574 Hz G6+6c (43) | 2196 Hz C#7-16c (42) | 2470 Hz D#7-14c (25) |
| C#6 | 634 Hz D#5+34c (41) | 1724 Hz A6-36c (44) | 2296 Hz D7-40c (36) | 2484 Hz D#7-3c (30) |

On body:

| fingering | mode 1 | mode 2 | mode 3 | mode 4 |
|---|---|---|---|---|
| D5 | 432 Hz A4-30c (38) | 1276 Hz D#6+43c (38) | 1958 Hz B6-15c (44) | 2514 Hz D#7+17c (37) |
| E5 | 514 Hz C5-31c (39) | 1472 Hz F#6-10c (41) | 2120 Hz C7+22c (43) | 2702 Hz E7+42c (30) |
| F#5 | 616 Hz D#5-16c (41) | 1690 Hz G#6+30c (44) | 2304 Hz D7-33c (39) | 2746 Hz F7-30c (25) |
| G5 | 678 Hz E5+47c (41) | 1794 Hz A6+33c (45) | 2390 Hz D7+30c (36) | 2750 Hz F7-27c (27) |
| A5 | 827 Hz G#5-8c (43) | 1982 Hz B6+6c (45) | 2470 Hz D#7-13c (25) | 2897 Hz F#7-37c (28) |
| B5 | 1022 Hz C6-41c (44) | 2146 Hz C7+43c (44) | 2474 Hz D#7-10c (26) |
| C#6 | 1268 Hz D#6+33c (46) | 2276 Hz C#7+45c (39) | 2498 Hz D#7+6c (31) |

Lip glide 150 to 1800 Hz at 3.5 kPa, D fingering, on section A: glide 152 to 316 Hz (D#3-36c to D#4+29c) for lips 155-920 Hz; glide 873 to 932 Hz (A5-14c to A#5-1c) for lips 926-1580 Hz; slot at 1441-1482 Hz (F#6+3c) for lips 1590-1778 Hz. (lips_glide_wide.wav)

## Section D: a closed 4 mm side tube on section A, jet at D5 fingering

### Passive effect (grade S): the jet's first two resonances by tube length

Standard acoustics, independent of the jet model. Depth: the first minimum of |Z_mouth + Z_bore| against the plain bore's (positive = shallower, a weaker note). Plain bore: 590 Hz, 1192 Hz.

| x (mm) | tube (mm) | tube quarter-wave (Hz) | first resonance | second resonance |
|---|---|---|---|---|
| 57 | 40 | 1968 | 585 Hz (-15 c), -0.1 dB | 1169 Hz (+1184 c), +7.0 dB |
| 57 | 50 | 1603 | 584 Hz (-19 c), -0.0 dB | 1155 Hz (+1163 c), +8.2 dB |
| 57 | 60 | 1353 | 582 Hz (-25 c), +0.0 dB | 1126 Hz (+1118 c), +12.1 dB |
| 57 | 70 | 1170 | 580 Hz (-31 c), +0.1 dB | 1062 Hz (+1018 c), +21.3 dB |
| 57 | 80 | 1030 | 577 Hz (-39 c), +0.3 dB | 976 Hz (+871 c), +32.9 dB |
| 57 | 90 | 921 | 574 Hz (-48 c), +0.6 dB | 892 Hz (+716 c), +36.9 dB |
| 57 | 100 | 832 | 570 Hz (-61 c), +1.2 dB | 1210 Hz (+1243 c), +7.5 dB |
| 57 | 110 | 759 | 564 Hz (-80 c), +2.3 dB | 752 Hz (+421 c), +28.7 dB |
| 57 | 120 | 698 | 554 Hz (-109 c), +4.1 dB | 708 Hz (+316 c), +24.3 dB |
| 57 | 130 | 646 | 540 Hz (-152 c), +6.9 dB | 670 Hz (+221 c), +19.1 dB |
| 57 | 140 | 601 | 522 Hz (-212 c), +10.3 dB | 644 Hz (+152 c), +13.9 dB |
| 57 | 150 | 562 | 500 Hz (-288 c), +13.6 dB | 628 Hz (+107 c), +9.8 dB |
| 57 | 160 | 528 | 476 Hz (-374 c), +16.5 dB | 618 Hz (+79 c), +7.0 dB |
| 57 | 170 | 497 | 452 Hz (-459 c), +18.9 dB | 611 Hz (+61 c), +5.2 dB |
| 57 | 180 | 470 | 430 Hz (-546 c), +20.9 dB | 606 Hz (+48 c), +4.1 dB |
| 57 | 190 | 446 | 410 Hz (-630 c), +22.5 dB | 604 Hz (+39 c), +3.3 dB |
| 57 | 200 | 424 | 392 Hz (-710 c), +23.9 dB | 601 Hz (+32 c), +2.7 dB |
| 57 | 210 | 404 | 374 Hz (-789 c), +25.0 dB | 599 Hz (+26 c), +2.3 dB |
| 57 | 220 | 386 | 358 Hz (-862 c), +26.0 dB | 597 Hz (+20 c), +2.1 dB |
| 57 | 230 | 370 | 344 Hz (-934 c), +26.9 dB | 596 Hz (+18 c), +1.8 dB |
| 57 | 240 | 355 | 331 Hz (-1001 c), +27.6 dB | 594 Hz (+13 c), +1.7 dB |
| 80 | 40 | 1968 | 583 Hz (-21 c), +0.1 dB | 1178 Hz (+1196 c), +7.1 dB |
| 80 | 50 | 1603 | 581 Hz (-27 c), +0.2 dB | 1168 Hz (+1182 c), +8.3 dB |
| 80 | 60 | 1353 | 579 Hz (-33 c), +0.3 dB | 1146 Hz (+1150 c), +12.4 dB |
| 80 | 70 | 1170 | 576 Hz (-42 c), +0.5 dB | 1084 Hz (+1054 c), +24.8 dB |
| 80 | 80 | 1030 | 573 Hz (-51 c), +0.8 dB | 996 Hz (+907 c), +44.3 dB |
| 80 | 90 | 921 | 568 Hz (-64 c), +1.3 dB | 1210 Hz (+1243 c), +7.0 dB |
| 80 | 100 | 832 | 564 Hz (-80 c), +2.1 dB | 830 Hz (+591 c), +33.1 dB |
| 80 | 110 | 759 | 556 Hz (-103 c), +3.3 dB | 770 Hz (+462 c), +27.8 dB |
| 80 | 120 | 698 | 546 Hz (-136 c), +5.2 dB | 721 Hz (+347 c), +22.9 dB |
| 80 | 130 | 646 | 532 Hz (-181 c), +7.9 dB | 682 Hz (+252 c), +18.1 dB |
| 80 | 140 | 601 | 514 Hz (-240 c), +11.0 dB | 656 Hz (+182 c), +13.7 dB |
| 80 | 150 | 562 | 492 Hz (-313 c), +14.1 dB | 638 Hz (+134 c), +10.1 dB |
| 80 | 160 | 528 | 470 Hz (-394 c), +16.9 dB | 626 Hz (+103 c), +7.6 dB |
| 80 | 170 | 497 | 448 Hz (-479 c), +19.3 dB | 618 Hz (+80 c), +5.8 dB |
| 80 | 180 | 470 | 426 Hz (-562 c), +21.3 dB | 612 Hz (+63 c), +4.6 dB |
| 80 | 190 | 446 | 407 Hz (-643 c), +23.0 dB | 608 Hz (+52 c), +3.8 dB |
| 80 | 200 | 424 | 388 Hz (-723 c), +24.5 dB | 604 Hz (+42 c), +3.2 dB |
| 80 | 210 | 404 | 372 Hz (-798 c), +25.8 dB | 602 Hz (+35 c), +2.8 dB |
| 80 | 220 | 386 | 356 Hz (-872 c), +26.9 dB | 600 Hz (+28 c), +2.5 dB |
| 80 | 230 | 370 | 342 Hz (-942 c), +27.8 dB | 598 Hz (+23 c), +2.2 dB |
| 80 | 240 | 355 | 330 Hz (-1009 c), +28.6 dB | 596 Hz (+18 c), +2.1 dB |

### What the jet model does with it (grade X)

Regime and level at the mic (window and foot, coherent). 'Two voices' = strong spectral peaks off one harmonic series. The plain Straight row is the control: at 700 Pa the fitted model already sits in a high-mode window there, so two-voice results at 700 Pa are not the tube's doing.

| x from labium (mm) | tube (mm) | end | feedback gain | 700 Pa | 1000 Pa | 1400 Pa |
|---|---|---|---|---|---|---|
| - | - | none | 0.0 | **two voices**: 586 Hz (-12 dB) with 2443 Hz (0 dB), 89 dB | single, 588 Hz (D5+3c), 83 dB | single, 590 Hz (D5+7c), 84 dB |
| 34 | 60 | closed | 0.0 | single, 584 Hz (D5-8c), 82 dB | single, 587 Hz (D5-0c), 82 dB | single, 590 Hz (D5+7c), 82 dB |
| 34 | 90 | closed | 0.0 | single, 580 Hz (D5-20c), 81 dB | single, 584 Hz (D5-10c), 82 dB | single, 587 Hz (D5-1c), 82 dB |
| 34 | 120 | closed | 0.0 | single, 571 Hz (C#5+50c), 81 dB | single, 574 Hz (D5-39c), 81 dB | single, 577 Hz (D5-30c), 80 dB |
| 34 | 160 | closed | 0.0 | **two voices**: 2416 Hz (-12 dB) with 4359 Hz (-10 dB), 60 dB | **two voices**: 2439 Hz (-4 dB) with 3063 Hz (0 dB), 61 dB | **two voices**: 1170 Hz (-18 dB) with 3692 Hz (-14 dB), 63 dB |
| 57 | 60 | closed | 0.0 | **two voices**: 581 Hz (-12 dB) with 2446 Hz (0 dB), 90 dB | single, 585 Hz (D5-8c), 83 dB | single, 587 Hz (D5-0c), 83 dB |
| 57 | 90 | closed | 0.0 | single, 576 Hz (D5-35c), 82 dB | single, 579 Hz (D5-25c), 82 dB | single, 582 Hz (D5-16c), 82 dB |
| 57 | 110 | closed | 0.0 |  | single, 571 Hz (D5-48c), 81 dB | single, 574 Hz (D5-40c), 80 dB |
| 57 | 120 | closed | 0.0 | **two voices**: 561 Hz (-11 dB) with 2448 Hz (0 dB), 88 dB | **two voices**: 565 Hz (0 dB) with 3061 Hz (-16 dB), 80 dB | single, 567 Hz (C#5+39c), 78 dB |
| 57 | 130 | closed | 0.0 |  | **two voices**: 555 Hz (-9 dB) with 3049 Hz (0 dB), 83 dB | **two voices**: 557 Hz (0 dB) with 1185 Hz (-7 dB), 71 dB |
| 57 | 140 | closed | 0.0 |  | **two voices**: 1178 Hz (-4 dB) with 3007 Hz (0 dB), 61 dB | single, 1182 Hz (D6+11c), 71 dB |
| 57 | 150 | closed | 0.0 |  | **two voices**: 1178 Hz (-6 dB) with 3081 Hz (0 dB), 61 dB | single, 1178 Hz (D6+6c), 74 dB |
| 57 | 160 | closed | 0.0 | single, 2444 Hz (D#7-32c), 96 dB | **two voices**: 627 Hz (-10 dB) with 3069 Hz (0 dB), 61 dB | single, 1175 Hz (D6+1c), 74 dB |
| 57 | 180 | closed | 0.0 |  | single, 612 Hz (D#5-29c), 82 dB | single, 614 Hz (D#5-24c), 78 dB |
| 57 | 200 | closed | 0.0 |  | single, 605 Hz (D#5-49c), 81 dB | single, 607 Hz (D#5-43c), 81 dB |
| 57 | 240 | closed | 0.0 |  | single, 597 Hz (D5+28c), 83 dB | single, 600 Hz (D5+37c), 84 dB |
| 80 | 60 | closed | 0.0 | **two voices**: 579 Hz (-14 dB) with 2453 Hz (0 dB), 91 dB | single, 582 Hz (D5-16c), 83 dB | **two voices**: 584 Hz (0 dB) with 3692 Hz (-20 dB), 83 dB |
| 80 | 90 | closed | 0.0 | single, 572 Hz (D5-47c), 81 dB | single, 575 Hz (D5-37c), 82 dB | single, 578 Hz (D5-29c), 81 dB |
| 80 | 120 | closed | 0.0 | **two voices**: 554 Hz (-14 dB) with 2465 Hz (0 dB), 89 dB | **two voices**: 557 Hz (-7 dB) with 3062 Hz (0 dB), 85 dB | single, 1185 Hz (D6+16c), 81 dB |
| 80 | 160 | closed | 0.0 | single, 2431 Hz (D#7-41c), 96 dB | **two voices**: 636 Hz (-14 dB) with 3069 Hz (0 dB), 62 dB | single, 1177 Hz (D6+3c), 80 dB |
| 57 | 120 | closed | 0.1 |  | **two voices**: 565 Hz (0 dB) with 3061 Hz (-19 dB), 80 dB |  |
| 57 | 120 | closed | 0.3 |  | single, 565 Hz (C#5+31c), 79 dB |  |
| 57 | 90 | open | 0.0 |  | single, 598 Hz (D5+31c), 82 dB |  |
| 57 | 120 | open | 0.0 |  | single, 594 Hz (D5+21c), 83 dB |  |
