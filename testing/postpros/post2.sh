#!/usr/bin/env bash 

# An example script to be launched by the postpros plugin of an ECLIS
# simulation and which performs some post-processing (and which does 
# not invoke any 'relance'

# It will be launched by the Eclis plugin in one of the following forms :
#   - $0 --name : 
#        for returning the post pro name (should be non-ambiguous for a given simulation)
#   - $0 $EXPNS $DIRREL $RESDATE $NMONTH $log --run 
#        for actually post-processing NMONTH of data from RESDATE

# For the run case, it should :
#  - decide if there is enough data to post-process
#  - if yes, launch a batch job to do so
#     that batch job could e.g. first erase the 
#     outputs it is going to re-generate (even on the
#     archive machine), if they pre-exist
#     The batch job should have its dedicated working dir, different 
#     from the one for another launch date (as post-pro may run simultaneously)
#  - report its successful completion in file $log by 
#     adding end date  (and some comment if needed) at end 
#     of a line which shows $RESDATE $NMONTH


# This example does almost nothing, yet, except checking 
# the number of monthly outputs available from the launch date
# for Nemo case

# The test could be more stringent, and for instance consider only 
# the outputs which have been created by a single run

# As an alternate case, it could e.g. decide to process only every
# available full year which ends in [RESDATE, RESDATE+NMONTH]

# This example uses CliMAF
set -x

name=post2
set -e
if [[ "$*" == *--name ]] ; then echo $name ; exit 0 ; fi

if [[ "$*" == *--install ]] ; then exit 0 ; fi

if [[ "$*" == *--run ]] ; then 
    echo "We are in postpro post2"
    EXPID=$1 ; RELDIR=$2 ; RESDATE=$3 ; NMONTH=$4; log=$5
    # Source simulation conf file
    set +x
    . $RELDIR/$EXPID.conf

    set -x
    
    RUNSTART=${RESDATE:0:6}    
    # Check Nemo output dir names in simulation file transfer directory
    all_months_from_dirname=$(ls -d ${FTEXP}/ocedir.* | sed -r -e s/.*ocedir.//)

    # Select only the directories corresponding to the run
    newmonths="" ; n=0
    for d in $all_months_from_dirname ; do
	if [ $d -ge $RUNSTART -a $n -lt $NMONTH ] ; then 
	    newmonths+=$d" " ; n=$((n+1))
	fi
    done
    
    # process, through a batch job, if there is enough outputs 
    if [ $newmonths ]; then 
	cd $(dirname $log)
	cat > job <<-EOF
		#!/usr/bin/env bash
		#SBATCH --verbose
		#SBATCH --job-name=$EXPID_$name_$RESDATE
		#SBATCH --nodes=1
		#SBATCH --ntasks=1
		#SBATCH --cpus-per-task=1 
		#SBATCH --time=5
		#SBATCH --mem=3gb
		#SBATCH --partition=normal32
		set -x
		# Create, and move to, working dir 
		wkdir=$FTEXP/${name}_${RESDATE} ; mkdir -p \$wkdir ; cd \$wkdir
		module() { eval \$(/opt/modules/default/Modules/bin/modulecmd bash \$*); }
		module load python/2.7.5 nco ncview ncl
		export CLIMAF_CACHE=$WORKDIR/climaf_cache
		for month in $newmonths ; do
		   ~senesi/climaf/bin/climaf <<-EOJ
			# Ici, accés non-générique à des sortie de la simu - à améliorer
			a=fds("${FTEXP}/ocedir.\${month}/corpost_1d_19480101_19480101_diaptr_0000.nc", \
			  simulation="corpost",variable="sohtatl",period="19480101",model="CNRM-CM")
			b=time_average(a)
			f=plot(b,title='b')
			cfile(f,"$RELDIR/figure.png")
			EOJ
		done
		echo Finished for $RESDATE  > $log
		EOF
	sbatch job
	echo Launched $RESDATE $newmonths > $log
    else 
	echo Nothing to do for $RESDATE $newmonths > $log
    fi
else
    echo "unkown main option in $*"
    exit 1
fi
