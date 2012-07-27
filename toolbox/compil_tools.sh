SOURCES="post_river"
for S in $SOURCES
do
  sxf90 -o $S $S.f90
done
datres_alldate