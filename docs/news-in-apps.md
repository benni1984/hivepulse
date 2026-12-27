# News in the apps (#736)

**Built:** Settings → News (list, unread dot) and a dismissible banner on the apiary list for entries
marked *important*. Contract: `docs/api-contract.md`, "News". No new endpoint; the only server change is
the `important` column (migration 026).

## Options that were decided against for now

Written down so the next person does not start from zero. None of this exists in the code.

### Push for news (opt-in)

- A separate switch "News" in Settings → Reminders, **off by default**, apart from the inspection reminders.
- A news entry would need a "send push" flag; the server sends to users who switched it on, in the text
  of `users.locale`, through `app/utils/push.py` (the reminders already use it).
- Apple wants opt-in for anything that is not transactional (guideline 4.5.4); a push on every entry would
  also be switched off quickly. Rarely: at most about once a month.
- Needs: migration (user flag, entry flag), contract, both apps' settings, a sender job, and the sent state
  of an entry so it never goes out twice.

### E-mail for news

- Only with explicit consent (GDPR and German UWG), same pattern as `reminder_email_enabled`: its own
  flag, off by default, an unsubscribe link in every mail, the language of `users.locale`.
- Leave it until push has shown whether the in-app feed reaches too few people.

### Audiences

Target an entry by region, supporters only or hornet users. Only matters once push or e-mail exist; the
feed shows everything to everybody.
