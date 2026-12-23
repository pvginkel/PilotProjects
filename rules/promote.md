# A promotion

What a promotion to production needs, the same in every project: Pilot's check before it, then
the one step it publishes, the job and its parameter, the wait on the build, the read of
production through `cexec iac`, and what else is running. The worker runs outside the store, so a
promotion's brief carries the text of In a promotion's brief, copied verbatim
(`rules/work-items.md`): Pilot's server appends the grants text to the brief, and nothing of this
file; the brief names the rest, the application, its commit and what the close-out owes after it.

## The check before a promotion

Pilot starts a promotion's work item where the handbook's rules on other work running let it,
and a close-out's promotion besides only once the run's continuation has ended
(`rules/routing.md`'s A close-out's promotion): what else of the project runs is Pilot's check,
made before the start, never the worker's. It reads `pilot.py items list --open --kind work`, the
workers' runs alone, each line's state after `open` as the record holds it: one `held`,
`starting`, `running` or `idle` is running and holds the promotion; one `stopped` or `failed`
waits on a person and holds nothing. No job of yours is a line of it, the one making the check
included, and none holds a promotion.

## In a promotion's brief

```text
A promotion to production, the same in every project:

- Your one step, first: Pilot shows a promotion's time left from the one step you publish through
  its `set_progress` tool, `mcp__pilot__set_progress`, each call the whole list, that step alone
  with its `code`, `label` and `kind`. At your start, before anything else, note the time,
  `date +%s`, and make two calls: `[{"code": "promote", "label": "Promote to production",
  "kind": "promote", "state": "pending"}]`, then the same with `"state": "active"`. Pending comes
  first, in a call of its own: a step first published `active` leaves a timing no estimate
  counts. At your end, before your turn's last line, a third call: the same with
  `"state": "done"` and `"duration"`, the whole seconds since your start, as a number. A call
  Pilot refuses holds nothing of the promotion: go on.
- The job: the application's promotion job, `<App>/Promote-PRD`, in its Jenkins folder beside its
  build job, `<App>/Build-Main`. It runs `Jenkinsfile.promote` in the application's deploy
  repository, whose header names the job on its `Job:` line and says what each parameter takes:
  that header is the one read the job needs. PilotApp's is `PilotApp/Promote-PRD`, in PilotDeploy,
  with one parameter, `commit`: the commit on PilotDeploy's `main` to promote, its tip when empty.
- The build first: what is promoted is a build the dev stage already runs. Wait on the build of
  the application's commit the brief names, the pipelines it triggers and the dev stage's roll:
  `timeout 1800 track_build.py <App>/Build-Main --hash <the application's commit> --diagnose`
  (in `~/.local/bin`), whose summary and exit status say how each went. A build that failed is
  reported, never promoted.
- The deploy commit, from the build: the brief names the application's commit alone, and the job's
  `commit` takes the deploy repository's, which exists only once the build has pinned it. The
  build's console names it on its pin line, PilotApp's `pvginkel/PilotDeploy <sha> pins
  config/dev/values.yaml, …`: `curl -fsS -u "$JENKINS_USER:$JENKINS_TOKEN"
  "$JENKINS_URL/job/<App>/job/Build-Main/<n>/consoleText"`, `<n>` the build track_build.py's
  summary names. Pass that commit: never the application's, which the job refuses as not on
  `main`, and never none, which promotes the deploy repository's tip, which a later build may
  have moved past. A build whose description opens with `Skipped:`, read with
  `api/json?tree=description` in place of `consoleText`, pinned nothing, and its console has no pin
  line: read the console of the build its description names instead. That one can have skipped too:
  go on until one has a pin line, and pass the commit on it. It is still the right one to promote,
  since nothing but docs or environment configuration changed in between.
- What else is running: Pilot started this work where the project's rules on other work running
  let it, and that check is Pilot's, never yours: a session you see running holds nothing. The
  job's own builds are yours to read: `curl -fsS -u "$JENKINS_USER:$JENKINS_TOKEN"
  "$JENKINS_URL/job/<App>/job/Promote-PRD/api/json?tree=nextBuildNumber,lastBuild%5Bnumber,building%5D"`.
  A last build still building is another promotion: follow it to its end with
  `track_build.py <App>/Promote-PRD --buildnr <its number>` before you start yours.
- The start and its wait: the job's `nextBuildNumber`, read as above, is the build your start
  makes. Start it through Jenkins's API, a `--data-urlencode` for each parameter its header names;
  PilotApp's: `curl -fsS -X POST -u "$JENKINS_USER:$JENKINS_TOKEN"
  "$JENKINS_URL/job/<App>/job/Promote-PRD/buildWithParameters"
  --data-urlencode "commit=<the deploy commit>"`.
  Then wait on it through production's roll:
  `timeout 1800 track_build.py <App>/Promote-PRD --buildnr <n> --diagnose`.
- A promotion that restarts your own environment, as `KubeCoder/Promote-PRD` restarts every running
  environment on production: the restart cuts your turn off, and Pilot resumes this work after it,
  with its brief whole again. Before you start the job, write what you hand on under `/work`, since
  `/tmp` is lost, the number of the build your start makes above all; resumed, read it there and
  follow that build, never starting a second. Call no `queue_resume_nudge`: it refuses a headless
  session.
- Production, read: kubectl runs in the `iac` tool container, `cexec iac kubectl …`, on the
  default kubeconfig, whose context `prd` is production's; a read is all a promotion needs of it.
  The stage's pods and the image each runs show what production now runs; PilotApp's:
  `cexec iac kubectl -n pilot-prd get pods -l app.kubernetes.io/name=pilot -o jsonpath='{..image}'`,
  which names the build promoted as `prd-<n>`.
- Your turn's last line names the promotion's build, the commit it promoted and the image
  production runs.
```
