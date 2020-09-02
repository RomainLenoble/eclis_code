#!/usr/bin/env bash

# Launch assemble_and_QC.py

[[ $(uname -n) == beaufix* ]] && module load python/2.7.5-2 2>/dev/null
[[ $(uname -n) == prolix*  ]] && module load python/2.7.5   2>/dev/null
[[ $(uname -n) == belenos*  ]] && module load python/2.7.17   2>/dev/null
[[ $(uname -n) == taranis*  ]] && module load python/2.7.17   2>/dev/null

here=$(cd $(dirname $0); pwd)
python $here/assemble_and_QC.py $*
