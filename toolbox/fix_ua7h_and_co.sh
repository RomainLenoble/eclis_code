#!/usr/bin/env bash
# Check that

#  6hrPlev : hus4 et wap4
#  6hrPlevPt : hus7h, ta7h, ua7h, va7h, wbtemp7h, zg7h
#  Omon : ficeberg2d, hfsifrazil2d

#  P1) Fichiers où le nom de variable comporte un suffixe 7h ou 4 ou 27 ou 2d :
#   - ils sont à renommer sans le suffixe; il se peut qu'il y ait déja des fichiers dans la meme table
#     avec le meme nom de variable sans suffixe, ce qui serait un pb plus sérieux, détecté par nctime
#   - ils peuvent comporter un nom de variable avec suffixe, qu'il faut alors renommer sans le suffixe


# Ce 2° cas n'est pas traité
#  P2) Expé amip ou historical faite sans les bons settings (cf infra) : elles pourraient avoir produit ua,va,ta dans la table 6hrPlevPt en 3 niveaux au lieu de 7 niveaux

set -ex

issues="hus4_6hrPlev wap4_6hrPlev "
issues+="hus7h_6hrPlevPt ta7h_6hrPlevPt ua7h_6hrPlevPt va7h_6hrPlevPt wbtemp7h_6hrPlevPt zg7h_6hrPlevPt "
issues+="ficeberg2d_Omon hfsifrazil2d_Omon "

for i in $issues ; do
    match=$(ls ${i}_*.nc 2>/dev/null || :)
    [ -z $match ] && continue 
    var=$(echo $i | cut -d _ -f 1) # varname with suffix
    # varname without suffix
    varwos=$var ; varwos=${varwos/7h/} ; varwos=${varwos/2d/}; varwos=${varwos/4/}
    for m in $match; do
	# Check if Netcdf variable name has the suffix
	varinfile=$(ncdump -h $m | grep -E "float *[^ ]* *(time,.*) ;")
	if [[ $varinfile == *$var* ]] ; then
	    # NetCDF var has wrong name -> rename without suffix
	    ncrename -Oh -v ${var},${varwos} $m
	    ncatted -Oh -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $m
	fi
	# Rename file
	mv $m ${m/$var/$varwos}
    done
done

