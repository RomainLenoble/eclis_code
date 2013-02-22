# -*- mode:shell-script -*-

"This file is the set of commands that have to be included by CNRM-CM
to add chemical and arerosols species handling to CNRM-CM.  You tell
CNRM-CM to use it by adding the path for the current file to variable
PLUGINS (in the experiment 'param_' file). It will dispatch these
commands at various stages of the run. See CNRM-CM doc for details

The parameters which defaut values are set in section USER_INSTALL
should be changed in the experiment 'param_' file rather than
here. See example in next section [ PARAM_EXAMPLE ]

You should of course use relevant Arpege binary and namelist ..."

##########################################################

[ PARAM_EXAMPLE ] # This is an example of a sequence to put in your 
# param_ file if you are not OK with default values of PLUGIN_INSTALL 

# Tables for photolysis 
FORJDA=~mrgu548/clim/jdata/_JdataMM.bin
YEAR_H2SO4=1889

# Assume I want to use an alternate set of species coefficients, Tanre's 
jeu_de_forcages2=~mrgu556/clim/aero_Tanre_${GEOM}/ESPECE_MM_T63.txt

# But I want to keep Morcrette's one for VOLE !
FORAERVOLE=~mrgs525/clim/aero_Morcrette_${GEOM}/vole_MM_T63.txt}

##########################################################
[ PLUGIN_PREINSTALL ]

# Setting plugin-specific default values for variables having another
# default value for CM
UPDNAMARP=${UPDNAMARP:-~mrgs525/aurore/toolbox/V5/update_namarp.chem_clx.sh}

##########################################################
[ PLUGIN_INSTALL ]

# Tables for photolysis - defaults values
YEAR_JDA=${YEAR_JDA:-no}      ; FORJDA=${FORJDA:-~mrgs536/clim/jdata/_JdataMM.bin}
YEAR_JDAN=${YEAR_JDAN:-no}    ; FORJDAN=${FORJDAN:-/cnrm/gc/mrgs/mrgs509/clim/jdata/_JdataMMmin.bin}
YEAR_JDAX=${YEAR_JDAX:-no}    ; FORJDAX=${FORJDAX:-/cnrm/gc/mrgs/mrgs509/clim/jdata/_JdataMMmax.bin}
# H2SO4 for chemical scheme
YEAR_H2SO4=${YEAR_H2SO4:-2000} ; 
FORH2SO4=${FORH2SO4:-/cnrm/gc/mrgs/mrgs509/clim/chem_h2so4_${GEOM}/chem_h2so4.YYYYMM.ieee}
FORNDROP=${FORNDROP:-/cnrm/gc/mrgs/mrgs509/clim/chem_ndrop_${GEOM}/chem_ndrop.YYYYMM.ieee}

YEAR_AER=${YEAR_AER:-2000}
# Prognostic aerosols. Defaults value are based on a single pattern depending or not on the year
jeu_de_forcages1=${jeu_de_forcages1:-~mrgs525/clim/emis_aero_aerocom-II-accmip_${GEOM}_v2/ESPECE_YYYYMM_aerocom2accmip_${GEOM}.txt}
jeu_de_forcages2=${jeu_de_forcages2:-~mrgs525/clim/aero_Morcrette_${GEOM}/ESPECE_MM_T63.txt}


echo -e "\n# Aerosol/chemical scheme variables set by plugin chemistry" >> $RELEXP/$EXPID.conf ; 

for nomforcage in FORAERLTS FORAERDEP FORAERSCC \
    FORAERVOLC FORAERVOLE FORAERSOA ; do
    eval valforcage=\$$nomforcage 
    if [ -z $valforcage ] ; then # Valeur specifique non fournie
	espece=$(echo ${nomforcage/FORAER/} | tr [:upper:] [:lower:]) 
	valforcage=${jeu_de_forcages2/ESPECE/$espece} 
    fi
    check_forcing_file $nomforcage $valforcage $YEAR_AER $INIDATE $GEOM >> $$.diag
    err=$(( err + $? ))
    echo "$nomforcage=$valforcage" >> $RELEXP/$EXPID.conf ; 
done

for nomforcage in FORAERBCBF FORAERBCFF \
    FORAERBCGF FORAEROMBF FORAEROMFF FORAEROMGF FORAERSO2L FORAERSO2H \
    FORAERSOGF ; do
    eval valforcage=\$$nomforcage 
    if [ -z $valforcage ] ; then # Valeur specifique non fournie
	espece=$(echo ${nomforcage/FORAER/} | tr [:upper:] [:lower:]) 
	valforcage=${jeu_de_forcages1/ESPECE/$espece} 
    fi
    check_forcing_file $nomforcage $valforcage $YEAR_AER $INIDATE $GEOM >> $$.diag
    err=$(( err + $? ))
    echo "$nomforcage=$valforcage" >> $RELEXP/$EXPID.conf ; 
done

UPDJDATA=/cnrm/gc/mrgs/mrgs509/arpege/library/updjdata

for var in  YEAR_JDA YEAR_JDAN YEAR_JDAX YEAR_H2SO4 YEAR_AER  \
    FORJDA FORJDAN FORJDAX FORH2SO4 FORNDROP UPDJDATA; do
    eval val=\$$var ; 
    echo "$var=$val" >> $RELEXP/$EXPID.conf 
done

#################################################################################

[ PLUGIN_COMPUTE_BEFORE]

  ln -sf ${UPDJDATA} updjdata

  ln -sf $( FORCING $FORH2SO4 $YEAR $MONTH $YEAR_H2SO4 ) aero_chem_h2so4
  ln -sf $( FORCING $FORNDROP $YEAR $MONTH $YEAR_H2SO4 ) aero_chem_ndrop
  ln -sf $( FORCING $FORAERLTS  $YEAR $MONTH $YEAR_AER ) lts
  ln -sf $( FORCING $FORAERDEP  $YEAR $MONTH $YEAR_AER ) dep
  ln -sf $( FORCING $FORAERSCC  $YEAR $MONTH $YEAR_AER ) scc
  ln -sf $( FORCING $FORAERBCBF $YEAR $MONTH $YEAR_AER ) bcbf
  ln -sf $( FORCING $FORAERBCFF $YEAR $MONTH $YEAR_AER ) bcff
  ln -sf $( FORCING $FORAERBCGF $YEAR $MONTH $YEAR_AER ) bcgf
  ln -sf $( FORCING $FORAEROMBF $YEAR $MONTH $YEAR_AER ) ombf
  ln -sf $( FORCING $FORAEROMFF $YEAR $MONTH $YEAR_AER ) omff
  ln -sf $( FORCING $FORAEROMGF $YEAR $MONTH $YEAR_AER ) omgf
  ln -sf $( FORCING $FORAERSO2L $YEAR $MONTH $YEAR_AER ) so2l
  ln -sf $( FORCING $FORAERSO2H $YEAR $MONTH $YEAR_AER ) so2h
  ln -sf $( FORCING $FORAERSOGF $YEAR $MONTH $YEAR_AER ) sogf
  ln -sf $( FORCING $FORAERVOLC $YEAR $MONTH $YEAR_AER ) volc
  ln -sf $( FORCING $FORAERVOLE $YEAR $MONTH $YEAR_AER ) vole
  ln -sf $( FORCING $FORAERSOA  $YEAR $MONTH $YEAR_AER ) soa

  # Mise a jour des constantes de photolyses
  cp $( FORCING $FORJDA $YEAR $MONTH $YEAR_JDA ) jdata
  cp $( FORCING $FORJDAN $YEAR $MONTH $YEAR_JDAN ) jdatamin
  cp $( FORCING $FORJDAX $YEAR $MONTH $YEAR_JDAX ) jdatamax
  ./updjdata > stdo_updjdata.lst 2>&1 || { cat stdo_updjdata.lst ; ls -l ; exit 1 ; }
# Instruction en double avec instruction dans le script et provoque plantage a l'execution
  #rm aero_bc aero_or aero_sd aero_ss aero_su aero_vo Const.Clim.O3 aero_chem_h2so4 aero_chem_ndrop

  mv stdo_updjdata.lst ${RELDIR:-$RELEXP}/last_stdo_updjdata.lst 

###############################################################################
[ PLUGIN_COMPUTE_END ]


