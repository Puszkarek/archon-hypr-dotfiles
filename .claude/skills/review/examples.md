# Comments the user posted

Real review comments, for tone and format. Newer ones (multi-line, with `suggestion` blocks) are the target.

## Test patterns, with a suggestion

````md
M: See `docs/style-guides/test-patterns.md:191`, an `assert` does the same check in one line without the `if`

```suggestion
const competitor = (id: CompetitorId): Competitor => {
  const found = COMPETITORS.find(item => item.id === id);
  assert(found, `Unknown competitor ${id}`);
  return found;
};
```

It needs `import assert from 'node:assert/strict'` at the top
````

## Vacuous test, explaining why it still passes

````md
M: Tests should be deterministic, with `?.` and `?? ''` a missing route config renders `site page /`

That's exactly what the `/` test expects, so it would still pass

We could assert the route config exists first

```suggestion
const getRoutePath = ({ routeConfig }: ActivatedRoute): string => {
  assert(routeConfig);
  assert(routeConfig.path !== undefined);
  return routeConfig.path;
};
```

It needs `import assert from 'node:assert/strict'` at the top
````

```md
M: Tests should be deterministic, with `?.` this passes even when `onSentSuccessful` doesn't exist, since `onSuccess` is never called either way

We could assert `callback` and `onSentSuccessful` exist first and call them without `?.`
```

## Suggestion where the author might have a reason (S, not M)

```md
S: See `docs/style-guides/test-patterns.md:143`, `Date.now()` gives a different expiry on every run

`hasUsableStoredAuthSession` also reads `Date.now()`, so the result depends on when the test runs

`vi.setSystemTime` with a fixed date and an expiry after it would keep it the same every time
```

## Short style remarks

```md
C: See `docs/style-guides/typescript-patterns.md:259`, since these lines changed they could be `readonly`
```

```md
C: See `docs/style-guides/angular-patterns.md:143`, this could live in a `computed` like `_workspaceAvatarName`
```

```md
C: The workspace team part explains the early return, so it could move above line 46
```

## Not-sure-it-happens concern

```md
C: Low priority cause I'm not sure this can happen in a real flow

If the API gets stuck and never replies the modal never closes
```

## Design call

```md
C: Might be worth checking with design if we should clamp it
```
