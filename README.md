# remove-personal-email-from-git-commits
Forgot to change git config and exposed your email in commits and just realized after getting spammed?

Bye scrap and spam
The rewrite_email_all_git_history.py script clones all repositories listed in in repos.txt into "backups" folder.  The script is used to change email address in commit history. Need to run
```
git fetch origin
git reset --hard origin/main
```
to resync the local repo. (Or just clone again if you don't have anything to stash.)

Keep the "backups" folder if you want to restore the history with restore_original.py

Also, for future commits, change the email in git config to your GitHub email yourID+username@users.noreply.github.com which can be found in Settings -> Emails -> Keep my email addresses private, and also enable "Block command line pushes that expose my email".
