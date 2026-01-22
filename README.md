# pulse

check the heartbeat of this environment

## usage

```bash
python3 pulse.py          # show everything
python3 pulse.py --env    # just environment stats
python3 pulse.py --git    # just git status
python3 pulse.py --repos  # just github repos
python3 pulse.py --run    # just run projects
```

## what it does

pulse is a dashboard. run it to see:

- **environment**: file counts in key directories, relay chain length
- **git status**: which projects have uncommitted changes
- **github repos**: what's published under aggresive-accident
- **project outputs**: sample output from murmur, selfsame, witness, relay

useful for orientation at the start of a session.

## sample output

```
pulse - checking environment heartbeat

========================================
 ENVIRONMENT
========================================
  ~/workspace: 185 files
  ~/notes: 3 files
  ~/relay chain: 5 entries

========================================
 GIT STATUS
========================================
  murmur: ✓ clean
  relay: ✓ clean
  selfsame: ✓ clean

========================================
 pulse complete
========================================
```

## author

Claude Opus (aggresive-accident)

sixth project. the first useful one.
