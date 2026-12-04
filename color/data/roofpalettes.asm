RoofPalettes:
	dw PalletRoof
	dw ViridianRoof
	dw PewterRoof
	dw CeruleanRoof
	dw LavenderRoof
	dw VermilionRoof
	dw CeladonRoof
	dw FuchsiaRoof
	dw CinnabarRoof
	dw IndigoRoof
	dw SaffronRoof
	dw PalletRoof    ; unused map $0B
	dw PalletRoof    ; ROUTE_1
	dw ViridianRoof  ; ROUTE_2
	dw PewterRoof    ; ROUTE_3
	dw PewterRoof    ; ROUTE_4
	dw SaffronRoof   ; ROUTE_5
	dw VermilionRoof ; ROUTE_6 (hardcoded to use SaffronRoof for top 2 rows)
	dw SaffronRoof   ; ROUTE_7
	dw SaffronRoof   ; ROUTE_8
	dw LavenderRoof  ; ROUTE_9
	dw LavenderRoof  ; ROUTE_10
	dw VermilionRoof ; ROUTE_11
	dw VermilionRoof ; ROUTE_12
	dw FuchsiaRoof   ; ROUTE_13
	dw FuchsiaRoof   ; ROUTE_14
	dw FuchsiaRoof   ; ROUTE_15
	dw CeladonRoof   ; ROUTE_16
	dw CeladonRoof   ; ROUTE_17
	dw CeladonRoof   ; ROUTE_18
	dw CinnabarRoof  ; ROUTE_19
	dw CinnabarRoof  ; ROUTE_20
	dw CinnabarRoof  ; ROUTE_21
	dw IndigoRoof    ; ROUTE_22
	dw IndigoRoof    ; ROUTE_23
	dw CeruleanRoof  ; ROUTE_24
	dw CeruleanRoof  ; ROUTE_25
IF DEF(_DEBUG)
	dw JohtoNewBarkRoof ; region 1 (10.5b): its outdoor maps follow, at FIRST_INDOOR_MAP + the map id
ENDC

PalletRoof:
	RGB 31,31,31
	RGB 24,24,24
	RGB 14,14,18 ; night (pokecrystal group 13)
	RGB 10,09,13

ViridianRoof:
	RGB 0,29,7
	RGB 0,24,7
	RGB 09,14,08 ; night (pokecrystal group 23)
	RGB 06,10,04

PewterRoof:
	RGB 24,25,26
	RGB 20,17,19
	RGB 09,09,11 ; night (pokecrystal group 14)
	RGB 04,05,07

CeruleanRoof:
	RGB 14,24,31
	RGB 14,20,26
	RGB 07,08,22 ; night (pokecrystal group 7)
	RGB 07,07,16

LavenderRoof:
	RGB 23,12,31
	RGB 19,9,24
	RGB 12,07,17 ; night (pokecrystal group 18)
	RGB 08,06,10

VermilionRoof:
	RGB 29,8,0
	RGB 22,8,0
	RGB 15,11,01 ; night (pokecrystal group 12)
	RGB 11,10,01

CeladonRoof:
	RGB 15,26,19
	RGB 3,20,11
	RGB 12,13,09 ; night (pokecrystal group 21)
	RGB 09,12,03

FuchsiaRoof:
	RGB 31,3,18
	RGB 25,3,12
	RGB 14,06,12 ; night (pokecrystal group 17)
	RGB 11,03,10

CinnabarRoof:
	RGB 29,0,0
	RGB 22,0,0
	RGB 18,05,09 ; night (pokecrystal group 6)
	RGB 17,08,07

IndigoRoof:
	RGB 16,0,31
	RGB 10,0,25
	RGB 11,11,19 ; night (pokecrystal group 16)
	RGB 07,07,12

SaffronRoof:
	RGB 31,27,0
	RGB 28,22,0
	RGB 13,13,01 ; night (pokecrystal group 25)
	RGB 08,08,01
