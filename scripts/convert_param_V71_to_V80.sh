#!/usr/bin/bash
# Convert an EClIS param file using EcliS V7.1 to a param file full adapted for V8.0
# Except the first line, ie the ECliS version to be used, none of the modification is mandatory
# Modifications allows to use keys as will be set in the EXPID conf file 
# If they are not changed in the param file, V80 will make the conversion at install stage but 
# this induces a mismatch in between names in the param file and in the EXPID.conf file
# Syntaxe  convert_param_V71_to_V80.sh param_V71 param_V80

file=$1
filo=${2:-${file}_e80}

sed -e s!/scratch/climat/APPS/eclis/V7.1!~voldoire/eclis/dev_v8!g \
      -e s!NMONTH!NMONTH_JOB!g  \
      $file > $filo

# Keys to be removed
for key in LIOXSAFE LIOXKEEP LIOXOUT LIOXRISKY LICEIOX LOCEREST LICEREST nogo ; do
    cp $filo tmp
    sed /$key/d tmp > $filo
done

# SFX keys to be renamed to LSM
for key in LLSMIOS LSMNAM LSMNAMREF LLSMOUT LSMRESARCH LSMOUTARCH LSMOUTTAR LSMOUTPATT DATLSMRES UPDCLILSM LSMSTEPOUT \
             LSMLISTOUT LSMRESOUT LSMRESIN LSMRESGEN LSMPGDIN DATA_LSM LSMPGD LSMRESOUT LSMRESIN LSMRESGEN LSMRESARCH \
             LSMREST POSTLSM YEAR_LSMCO2 LSM_SCENARIO YEARLSMLUC ; do
      refkey=${key/LSM/SFX}
      cp $filo tmp
      sed -e s!$refkey=!$key=!g tmp > $filo
done
# IOX keys to be renamed to IOS
for key in IOSOUTARCH IOSDIR IOSSAVEPER LOCEIOS LATMIOS LLSMIOS LRIVIOS ; do
      refkey=${key/IOS/IOX}
      cp $filo tmp
      sed -e s!$refkey=!$key=!g \
          -e s!\#$refkey!\#$key!g \
      tmp > $filo
done
echo ". \$installer \$*" >> $filo

# Misc check to avoid a problem - eventuality not found until now but useful to check
# LOCEREST and LICEREST should be removed but if LOCEREST was 0, need to check that no restart was specified (behavior has changed)
nolocerest=$( grep -c "^LOCEREST=0" $file )
ocerest=$( grep -c "^OCEREST=" $file )
[ $nolocerest -ge 1 ] && [ $ocerest -ge 1 ] && echo "LOCEREST is no longer used by ECliS V8.0, remove OCEREST if you want to start with no restart for the ocean"
nolicerest=$( grep -c "^LICEREST=0" $file )
icerest=$( grep -c "^ICEREST=" $file )
[ $nolicerest -ge 1 ] && [ $icerest -ge 1 ] && echo "LICEREST is no longer used by ECliS V8.0, remove ICEREST if you want to start with no restart for the ocean"

scyc=$( grep -c "SCYC" $file )
[ $scyc -ge 1 ] && echo "SCYC behavior has partially changed, refer to the documentation to be sure it does what you want"

rm tmp
chmod u+x $filo
