---
name: find-ugc-images
description: Find realistic lifestyle and creator photos in UGCdrop's image library. Use when the user asks for UGC photos, lifestyle images, or pictures for a carousel, slideshow, thumbnail or post.
---

# Find UGC images

Explicit user instructions win over anything here.

1. Call `search_images` with what the user describes (scene, person, mood). Show the thumbnails with their full-size links.
2. If the result says the library is a sample only (`entitled: false`), tell the user the full library comes with higher plans.
3. Only show images the tool returns.
