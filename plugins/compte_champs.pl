#!/usr/bin/perl -w
use strict;
my ($NFO,$NFM,$NFT,$NFC,$NFG,$NFE,$NFF)=(0,0,0,0,0,0,0);
my $entete=<>;
while (<>) {
  $_=~m/^................ (.) (.) (.) (.) (.) (.*)$/;
  $NFO+=1;
  $NFM+=1 if ( $2 > 0 );
  $NFG+=1 if ( $3 > 0 );
  $NFE+=1 if ( $4 > 0 );
  $NFF+=1 if ( $5 > 0 );
  $NFT+=1 if ( ($3+$4+$5)  > 0 );
  $NFC+=1 if ( $1*($3+$4+$5)  > 0 );
}
print "NFO=$NFO;NFM=$NFM;NFT=$NFT;NFC=$NFC;NFG=$NFG;NFE=$NFE;NFF=$NFF\n";
