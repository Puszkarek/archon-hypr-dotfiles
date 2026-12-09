# Comments as a reviewer

Real review comments I wrote by hand, for tone and format. Copy the tone and the line split, not the typos.

## Style guide rule, short

```md
M: this could be a regular method (see `angular-patterns.md:149`)
```

```md
M: private helpers should go after the protected/public methods (see `angular-patterns.md:324`)
```

## Style guide rule, with a suggestion

````md
M: (see `css-patterns.md:123`)

```suggestion
@media (prefers-reduced-motion: reduce) {
  :host {
    &.is-expanded {
      transition: none;
    }
  }
}
```
````

````md
M: we could do an early return so we follow the error-first approach (see `typescript-patterns.md:27`)

```suggestion
    if(!spacerHost) {
      return undefined;
    }
    return { target: this.elementRef.nativeElement, spacerHost };
  });
```
````

````md
M: we use `make` prefix to identify high order functions (see `typescript-patterns.md:94`)

```suggestion
export const makeHoldVirtualKeyboardOverlay = (): (() => void) => {
```
````

## Tests

```md
M: we could split this into one method per type, like `createNamedTableView` and `createNamedChartView`, so the `if (type === 'Chart')` goes away (see `test-patterns.md:265`)
```

## Short remarks

```md
M: this could be break it into multiple lines to make it easier to read
```

```md
S: We could use `track-action` in order to remove `_isSaving`
```

```md
S: we can use `packages/unvoidweb/std/src/iterable/sort-by.ts`
```

```md
C: we could replace `_isSubmitting` by `/packages/frontend/src/app/utils/track-action.ts`
```

```md
S: I found this name a bit confusing, maybe something like `hasTimerDockLocationChangedBetweenRoutes`
```

```md
M: Missing storybooks for this component
```

## A remark with the reason on the next lines

```md
M: since we export those values we should add a prefix, so they don't collide if another place needs something like `SCROLL_IDLE_MS`

maybe `WAIT_FOR_SCROLL_IDLE_MS`, or we could move them to `constants` folder if this is meant to be the standard
```

```md
S: we also have it at `packages/frontend/src/app/components/portable-time-entry-title-field/portable-time-entry-title-field.component.ts`

might be worth moving it to `app/constants/`
```

```md
C: this set keeps every `id` requested during the session, so it could grow quite large

we could clean up the `id`s no longer in use to keep it small
```

```md
C: might be worth limiting this cache

successful blobs stay in memory for the whole service lifetime, a limit like 2000 items would keep it from growing during long sessions
```

## A suggestion with the reason after it

````md
M: we could return early here (see `typescript-patterns.md:27`)

```suggestion
    const createdSpaceId = await firstValueFrom(modalReference.data$);
    if (!createdSpaceId) {
        return;
    }
    // ....remain code
```

this avoids nested ifs and makes the flow easier to follow
````

````md
M: we could use an `if` here, ternaries get hard to read once they're more than `a() ? b() : c()`

```suggestion
      if (principal) {
        return [{ ...principal, level: credential.level }];
      }
      return [];
```
````

## Real questions

```md
Q: is this reveal wrapper needed? looks like we could just move it to the bottom of the function
```

```md
Q: is there a reason for this to be public instead of protected?
```

```md
Q: are we using `packages/frontend/src/app/directives/textarea-autosize.directive.ts` here?

I think it would make this a lot simpler
```

## Not for this PR

```md
C: at first I thought this was the same as `PreventBackgroundScrollService`

we could rename it to `OverlayTargetRevealService` to make it clearer how the two are different

NOTE: `git mv` keeps the history
```
