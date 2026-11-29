# penczREQ 0.6.2

Search and request cards prefer a TMDB poster in the original language, then an untagged poster, then another language. Within each group, the highest average vote wins, followed by vote count. Exact ties use the ascending file path. If TMDB has no candidates, penczREQ uses the default poster or shows the localized missing-poster label.

All seasons share the series poster. A changed TMDB file path produces a new browser URL. Downloads become visible only after a complete, validated write. A failed refresh preserves the previous poster.

## Updating from 0.6.1

On the enrolled UAT instance, select **Apps → penczreq-update-uat → Update** once the candidate is available. Existing requests stay readable at their old poster URLs. In the administrator view, use **Refresh poster** on a request card to refresh that movie or all requested seasons of that series. The update requires no database migration or bulk cache refresh.
