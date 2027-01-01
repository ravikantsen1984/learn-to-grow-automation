# learn-to-grow-automation
Learn to Grow with Dr. Usha helps students and professionals grow in life and at work. We share short, simple videos on communication, listening skills, HR and workplace behaviour, with easy tips you can use the same day. New videos every week. Follow us


## How the Instagram automation works

- `videos/` holds the finished reels. This repository is public, so add a reel only when it can be seen.
- `posts.json` lists what to post and when.
- **Actions > 1 - Test connection** checks the key and a video. It posts nothing.
- **Actions > 2 - Post due reel** posts the next reel that is due. It runs only by hand for now.
- The Instagram key is stored as the secret `IG_ACCESS_TOKEN`. Never put it in a file. It lasts about 60 days.

Example for `posts.json`:

```json
[
  {
    "id": "body-language-1",
    "video": "videos/body-language-1.mp4",
    "caption": "Your caption and #hashtags",
    "when": "2027-01-12T19:00:00+05:30",
    "status": "scheduled"
  }
]
```

If a reel stays on `posting`, check Instagram before changing it back to `scheduled`.
