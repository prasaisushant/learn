#!/usr/bin/perl
# Adds up the receipts of a day. Each line on the input is one JSON object.
use strict;
use warnings;
use JSON::MaybeXS;

my %sum;
while (my $line = <STDIN>) {
    my $receipt = decode_json($line);
    $sum{ $receipt->{item} } += $receipt->{price};
}
printf "%-8s %6.2f\n", $_, $sum{$_} for sort keys %sum;
