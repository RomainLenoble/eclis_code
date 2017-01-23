ftput2 () {
while read loc dist; do
	[ ${loc:0:1} != / ] && loc=$(pwd)/$loc
	[ ${dist:0:1} != / ] && dist=${ARCHIVE_ROOT}/$dist
	[ -d $dist ] && dist=$dist/$(basename $loc)
	mkdir -p $(dirname $dist)
	cp $loc $dist
    done
}
FTPUT="ftput2 $FTPUTOPT " # Option for creating dirs

ftget2 () {
    while read dist loc; do
	[ ${dist:0:1} != / ] && dist=${ARCHIVE_ROOT}/$dist
	[ ${loc:0:1} != / ] && loc=$(pwd)/$loc
	cp $dist $loc
    done
}
FTGET="ftget2 $FTGETOPT"
