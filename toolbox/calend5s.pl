#!/usr/bin/perl -w
use strict;
#
# increase of a date by a delta (in hours)
#
# usage : ./calend5.pl YYYYMMDDHH
# output file in cc1
#
my $NINDAT=$ARGV[0];
my $DELTA=$ARGV[1];
my @lmonth =qw( 31 31 28 31 30 31 30 31 31 30 31 30 31 );
my($hour)=$NINDAT%100;
my $INDAT=$NINDAT/100;
my($day)=$INDAT%100;
my($month)=($INDAT/100)%100;
my($year)=($INDAT/10000)%10000;
my($cent)=($year/100)%100;
$lmonth[2]=29 if(($year % 4) == 0);
$lmonth[2]=28 if((($year % 100) == 0)&&(($cent % 4) != 0));
my($lastday)=$lmonth[$month];
$hour=$hour+$DELTA;
if($hour > 23){
  $hour=0;
  $day++;
  if($day > $lastday){
    $day=1;
    $month++;
    if ($month > 12){
      $month=1;
      $year++;
    }
  }
}
$NINDAT=$hour+100*$day+10000*$month+1000000*$year;
print  "$NINDAT\n";
