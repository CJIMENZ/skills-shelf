# cost_sum.awk: sum costs.tsv per deliverable.   Usage: awk -f cost_sum.awk costs.tsv
# Columns, tab-separated: deliverable, worker, total_tokens, seconds, verdict
# Tokens and seconds are summed separately. A cell that is not a number (n/a, blank, text)
# is counted in that column's "rows n/a" figure and is never dropped silently.
# Judging share = rows whose worker starts with "judge". Discarded share = verdict "discarded".
BEGIN { FS = "\t" }
{ sub(/\r$/, "") }
$0 == "" || $3 == "total_tokens" { next }
{
  d = $1; rows[d]++
  if ($3 ~ /^[0-9]+$/) {
    t[d] += $3
    if ($2 ~ /^judge/) tj[d] += $3
    if ($5 == "discarded") td[d] += $3
  } else tna[d]++
  if ($4 ~ /^[0-9]+(\.[0-9]+)?$/) s[d] += $4; else sna[d]++
}
END {
  for (d in rows) {
    printf "%s\t%d tokens (%d of %d rows n/a)\t%.0f s (%d of %d rows n/a)", d, t[d], tna[d], rows[d], s[d], sna[d], rows[d]
    if (t[d] > 0) printf "\tjudging %d%%\tdiscarded %d%%\n", int(100 * tj[d] / t[d] + 0.5), int(100 * td[d] / t[d] + 0.5)
    else printf "\tcost unknown\n"
  }
}
