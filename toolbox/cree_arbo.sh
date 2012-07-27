#
# Create a commend file to create a serie of directory
#  useful for machines where mkdir -p does not exist
#
chemin=$1
fic_cmd=$2
echo $1 > filetmp
awk ' BEGIN {FS="/"} { mem=""; j=1 ; while (j<=NF) { if (j >= 1) {printf("mkdir %s%s\n",mem,$j) ; mem=sprintf("%s%s/",mem,$j) } ; j++1 ;} ; }' filetmp >> $fic_cmd
rm filetmp

