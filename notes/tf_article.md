  What is solid enough to write about now:
  - The design. Named constructions with patterns underneath, offset-preserving
    masking, and waivers keyed to a hash of the text so they survive edits. These
    haven't changed in many tasks.
  - The measurement method. This is the part of most general interest:
    - prec* taken from your own edit history of LLM drafts, a label nobody had to
      assign by hand;
    - LRs against a matched pool of human specs, weighted equally across five sources;
    - before-and-after-LLM rates in arXiv papers as an independent check;
    - held-out replication, and candidate lists frozen before testing.
  - Results that have held up. The zero object relative (LR 14.3) and negated
    apposition (LR 19.6) have survived several reruns. The density result is suggestive
    but weaker (below). TF-020's null result is also worth reporting: a grammar-piece
    miner can't find a construction defined by a missing word. Negative results like
    that make a paper more credible.

  What would make a reviewer push back today:
  - One LLM source. The LLM corpus is 70 documents from one project, written with one
    tool and one style. A reader will ask whether the findings describe LLMs or that
    project. This is the biggest gap. A second LLM corpus from other models and other
    writers would close it, and no task on the roadmap does that yet.
  - One editor. Harvest labels come from your edits alone, and some results rest on
    very few of them. The density result, for example, rests on 25 accepted findings
    (debt row 5).
  - The newest pieces are unmeasured. The mined constructions aren't detectors yet;
    TF-021 does that.

  How I'd sequence it:
  1. Now:
     - an outline;
     - the problem, design and method sections;
     - a short related-work section built from the competitive review in notes/;
     - a claims-and-evidence table that ties each claim the paper wants to make to its
       roadmap section and says whether the evidence is enough yet.
  2. That table becomes the plan. Any claim marked "not enough yet" points to the next
     task. The second LLM corpus would probably come first.
  3. The results sections get written once TF-021 and a broader corpus are in.

  Writing the method now also tends to show which experiments matter for the argument,
  which is a better way to pick tasks than the debt list alone.

  Two practical points:
  - Privacy. Your specs can appear only as aggregates, and arXiv texts only as counts.
    The pacino blogs need a decision on whether they can be quoted. Most of the
    examples a paper needs can be synthetic, like the test rows.
  - ticfinder on the paper itself. Run it on the paper as you write. It's a nice
    demonstration, and the paper should pass its own tool.


