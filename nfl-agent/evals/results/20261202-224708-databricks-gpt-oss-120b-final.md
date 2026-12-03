# Eval: databricks-gpt-oss-120b final (20261202-224708)

Agent code: `nfl-agent/app`

**58/60 passed**

| Tier | Pass rate |
|---|---|
| 1 | 10/10 |
| 2 | 14/14 |
| 3 | 18/20 |
| 4 | 16/16 |

Median time 10.0s · 104 queries · 6 SQL errors

| Case | Result | Missing | Answer |
|---|---|---|---|
| lamar_2024_pass_tds | ✅ |  | **Lamar Jackson threw 41 passing touchdowns in the 2024 regular season.**  / Player / Team / Season / Passing TDs / /--------/------/--------/------------/ / Lamar Jackson / Baltimore Ravens / 2024 / 41 / |
| lamar_2024_pass_tds | ✅ |  | **Lamar Jackson threw 41 passing touchdowns in the 2024 regular season.**  / Player / Team / Season / Passing TDs / /--------/------/--------/------------/ / Lamar Jackson / Baltimore Ravens / 2024 / 41 / |
| allen_qb_2023_rush_yds | ✅ |  | **Josh Allen rushed for 524 yards in the 2023 regular season.**  / Player / Team / Season / Position / Rushing Yards / /--------/------/--------/----------/---------------/ / Josh Allen / Buffalo Bills / 2023 / QB / 524  |
| allen_qb_2023_rush_yds | ✅ |  | **Josh Allen rushed for 524 yards in the 2023 regular season.**  / Player / Team / Season / Rushing Yards / /--------/------/--------/---------------/ / Josh Allen / Buffalo Bills / 2023 / 524 /  *Data source: `workspace |
| sb_2020_result | ✅ |  | **Winner:** Tampa Bay Buccaneers   **Score:** Buccaneers 31, Chiefs 9    / Season / Super Bowl / Winning Team / Losing Team / Winning Score / Losing Score / /--------/------------/--------------/------------/------------ |
| sb_2020_result | ✅ |  | **Winner:** Tampa Bay Buccaneers   **Score:** Tampa Bay 31, Kansas City 9    *The Buccaneers defeated the Chiefs 31‑9 in Super Bowl LV, the championship game of the 2020 NFL season.* |
| niners_2019_total_wins | ✅ |  | **Answer:** The San Francisco 49ers won **15 games** in the 2019 season when regular‑season and playoff victories are combined.  **Supporting numbers**  / Season / Season type / Wins / /--------/-------------/------/ / 2 |
| niners_2019_total_wins | ✅ |  | **The San Francisco 49ers won 15 games in the 2019 season when regular‑season and playoff victories are combined.**  / Season / Regular‑Season Wins / Playoff Wins / **Total Wins** / /--------/--------------------/------- |
| mahomes_injury | ✅ |  | I’m sorry, but the available data set does not include current injury information, so I can’t tell whether Patrick Mahomes is injured right now. |
| mahomes_injury | ✅ |  | I’m sorry, but the available data does not include current injury information, so I can’t tell whether Patrick Mahomes is injured right now. |
| rush_td_leader_2023 | ✅ |  | **Leader:** Raheem Mostert (Miami Dolphins) – 18 rushing touchdowns in the 2023 regular season. |
| rush_td_leader_2023 | ✅ |  | **Leader:** Raheem Mostert (Miami Dolphins) – **18 rushing touchdowns** in the 2023 regular season.  / Player / Team / Rushing TDs (2023) / /--------/------/-------------------/ / Raheem Mostert / Miami Dolphins / 18 / / |
| wr_playoff_yds_2025 | ✅ |  | **Answer:** The wide receiver with the most receiving yards in the 2025 playoffs was **Puka Nacua**.  **Key supporting numbers (2025 postseason, wide receivers):**  / Player / Team / Receiving Yards / /--------/------/-- |
| wr_playoff_yds_2025 | ✅ |  | **Answer:** The wide receiver with the most receiving yards in the 2025 playoffs was **Puka Nacua** (Los Angeles Rams) with **332 receiving yards**.  **Key supporting numbers**  / Player / Team / Receiving Yards (2025 Pl |
| most_points_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most points in the 2025 regular season, with **518 points**. |
| most_points_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most points in the 2025 regular season, with **518 points**.  **Supporting data**  / Team (abbr.) / Team (full name) / Points Scored (2025 REG) / /--------------/-------------- |
| fewest_allowed_2025 | ✅ |  | **Answer:** The Seattle Seahawks allowed the fewest points in the 2025 regular season, giving up **292 points**.  **Supporting data**  / Team (2025 REG) / Points Allowed / /----------------/----------------/ / Seattle Se |
| fewest_allowed_2025 | ✅ |  | **Answer:** The Seattle Seahawks allowed the fewest points in the 2025 regular season, giving up **292 points**.  **Supporting data**  / Team (2025 REG) / Points Allowed / /----------------/----------------/ / Seattle Se |
| sack_leader_2025 | ✅ |  | **Leader:** Myles Garrett led the NFL in sacks during the 2025 regular season.    **Sacks:** 23.0 sacks    *Source: player_seasons view shows Myles Garrett (Cleveland Browns) with the highest sack total (23.0) for the 20 |
| sack_leader_2025 | ✅ |  | **Leader:** Myles Garrett (Cleveland Browns) – **23 sacks** in the 2025 regular season.  / Rank / Player / Team / Sacks / /------/--------/------/-------/ / 1 / Myles Garrett / Cleveland Browns / 23.0 / / 2 / Brian Burns |
| ypc_leader_2025 | ✅ |  | **De ’Von Achane** (Miami Dolphins) had the highest yards‑per‑carry among running backs with at least 150 carries in the 2025 regular season.  / Player / Team / Carries / Rushing Yards / Yards / Carry / /--------/------/ |
| ypc_leader_2025 | ✅ |  | **Answer:** De’Von Achane (Miami Dolphins) posted the highest yards‑per‑carry among running backs with at least 150 carries in the 2025 regular season.  / Player / Team / Carries / Rushing Yards / Yards per Carry / /---- |
| single_game_pass_yds_2024 | ✅ |  | **Most passing yards in a single regular‑season game (2024):** 509 yards by **Kirk Cousins** (Atlanta Falcons) in Week 5 vs. the Tampa Bay Buccaneers.    / Player / Team / Opponent / Week / Passing Yards / /--------/---- |
| single_game_pass_yds_2024 | ✅ |  | **Most passing yards in a single 2024 regular‑season game:** 509 yards – **Kirk Cousins** (Atlanta Falcons) in Week 5 vs. the Tampa Bay Buccaneers.  / Player (team) / Week / Opponent / Passing yards / /---------------/-- |
| bills_close_games | ✅ |  | **Buffalo Bills regular‑season record in games decided by 3 points or fewer (2020‑present): 16 wins – 13 losses (0 ties).**  / Season range / Wins / Losses / Ties / Total games / /--------------/------/--------/------/-- |
| bills_close_games | ✅ |  | **Buffalo Bills regular‑season record in games decided by 3 points or fewer (2020‑2026):** **16 wins – 13 losses** (no ties).  / Season range / Games ≤ 3‑point margin / Wins / Losses / /--------------/------------------- |
| most_improved_2025 | ✅ |  | **Team with the biggest regular‑season win increase (2024 → 2025):**   **New England Patriots – +10 wins**  / Season / Wins / /--------/------/ / 2024 (regular season) / 4 / / 2025 (regular season) / 14 / / **Increase**  |
| most_improved_2025 | ✅ |  | **Team with the biggest regular‑season win increase (2024 → 2025):** **New England Patriots** – **+10 wins**  / Season / Wins / /--------/------/ / 2024 (regular season) / 4 / / 2025 (regular season) / 14 / / **Increase* |
| qb_wins_vs_kc | ✅ |  | **Answer:** Josh Allen has the most wins as a starter against the Kansas City Chiefs since the 2018 season, with **6** victories (including regular‑season and playoff games).  **Supporting data**  / Quarterback / Wins vs |
| qb_wins_vs_kc | ✅ |  | **Answer:** Josh Allen has the most wins as a starter against the Kansas City Chiefs since the 2018 season, with **6 victories** (regular‑season and playoff games combined).  **Supporting data**  / Quarterback / Wins vs. |
| mahomes_playoff_record | ✅ |  | **Patrick Mahomes’ career playoff record as a starter:** **17 wins – 4 losses** (21 playoff starts).    / Result / Starts / /--------/--------/ / Wins   / 17 / / Losses / 4 / / **Total** / **21** /  *The counts come from |
| mahomes_playoff_record | ✅ |  | **Patrick Mahomes’ career playoff record as a starter:** **17 wins – 4 losses** (21 playoff starts).  / Metric / Value / /--------/-------/ / Playoff games started / 21 / / Wins as starter / 17 / / Losses as starter / 4  |
| chase_vs_ravens | ❌ | yards=1350, games=12 |  |
| chase_vs_ravens | ✅ |  | **Ja'Marr Chase has 1,350 receiving yards against the Baltimore Ravens in his career, accumulated over 12 games (regular‑season + playoffs).**  / Opponent / Receiving Yards / Games Played / /----------/----------------/- |
| saquon_100yd_2024 | ✅ |  | **Saquon Barkley had 14 games with 100 + rushing yards in the 2024 season (including the playoffs).**  / Season type / Games with ≥ 100 rushing yards / /-------------/--------------------------------/ / Regular season /  |
| saquon_100yd_2024 | ✅ |  | **Saquon Barkley rushed for 100 + yards in 14 games during the 2024 season (including the playoffs).**  / Season part / Games with ≥ 100 rushing yards / /-------------/------------------------------/ / Regular season / 1 |
| ot_games_2024 | ✅ |  | **Answer:** There were **16** regular‑season games that went to overtime in the 2024 season.  **Supporting data**  / Season / Game type / Overtime games / /--------/-----------/----------------/ / 2024   / Regular   / 16 |
| ot_games_2024 | ✅ |  | **Answer:** There were **16** regular‑season games that went to overtime in the 2024 season.  **Supporting data**  / Season / Game Type / Overtime Games / /--------/-----------/----------------/ / 2024   / REG       / 16 |
| home_win_pct_2024 | ✅ |  | **Home teams won 53.3 % of regular‑season games in 2024.**    - Total regular‑season games (2024): 272   - Home‑team victories: 145   - Percentage = 145 ÷ 272 × 100 = **53.3 %** (rounded to one decimal place). |
| home_win_pct_2024 | ❌ | pct=53.3 |  |
| big_fav_upsets_2025 | ✅ |  | **Answer:** In the 2025 regular season, teams that were favored by 7 points or more lost outright in **17 games**. |
| big_fav_upsets_2025 | ✅ |  | **Answer:** In the 2025 regular season, teams that were favored by 7 points or more lost outright in **17 games**.  **Supporting detail**  / Season / Favored‑by ≥ 7 pts losses (regular season) / /--------/--------------- |
| lions_one_score_2025 | ✅ |  | **Detroit Lions 2025 regular‑season record in one‑score games (≤ 8 points):** **3 – 5**    / Wins / Losses / Ties / Total one‑score games / /------/--------/------/-----------------------/ / 3 / 5 / 0 / 8 /  *The record  |
| lions_one_score_2025 | ✅ |  | **Detroit Lions 2025 regular‑season record in one‑score games (≤ 8‑point margin): 3 wins – 5 losses (0 ties).**  / Season / Team / One‑score games / Wins / Losses / Ties / /--------/------/----------------/------/------- |
| drafted_2025_rushers | ✅ |  | **Top rushers in the 2026 season who were drafted in 2025**  / Rank / Player / Rushing yards (2026) / /------/--------/----------------------/ / 1 / Ollie Gordon II / 673 / / 2 / Omarion Hampton / 663 / / 3 / Bhayshul Tu |
| drafted_2025_rushers | ✅ |  | **Top rushers in the 2026 season who were drafted in 2025**  / Rank / Player / Rushing yards (2026) / /------/--------/----------------------/ / 1 / Ollie Gordon II / 673 / / 2 / Omarion Hampton / 663 / / 3 / Bhayshul Tu |
| lions_4th_down_2025 | ✅ |  | **Detroit Lions fourth‑down attempts in the 2025 regular season:** 31   **Conversions:** 18   **Conversion rate:** 58.06 %  / Season / Team / Attempts / Conversions / Conversion % / /--------/------/----------/---------- |
| lions_4th_down_2025 | ✅ |  | **Detroit Lions fourth‑down attempts in the 2025 regular season:** 31   **Conversions:** 18    **Conversion rate:** 58.1 % (18 ÷ 31 × 100) |
| most_4th_attempts_2025 | ✅ |  | **Answer:** The New York Jets attempted the most fourth‑down plays in the 2025 regular season, with **41** attempts.  **Supporting data (2025 regular season):**  / Team / Fourth‑down attempts / /------/------------------ |
| most_4th_attempts_2025 | ✅ |  | **Answer:** The New York Jets attempted the most fourth‑down plays in the 2025 regular season, with **41** “went for it” attempts.  **Supporting data (2025 regular season)**    / Team / Fourth‑down attempts / /------/--- |
| third_down_epa_2025 | ✅ |  | **Answer:**   Jordan Love had the highest EPA per third‑down dropback among quarterbacks with at least 100 third‑down dropbacks in the 2025 regular season, posting **0.29 EPA per dropback**.  **Key numbers**  / Quarterba |
| third_down_epa_2025 | ✅ |  | **Answer:** Jordan Love had the highest EPA per third‑down dropback among quarterbacks with ≥ 100 third‑down dropbacks in the 2025 regular season.  / Quarterback / 2025 Third‑down Dropbacks / Total EPA on Third‑down Drop |
| third_down_rate_2025 | ✅ |  | **Team with the best third‑down conversion rate (2025 regular season):**   **San Francisco 49ers – 50.72 %**  / Team / Third‑down attempts / Conversions / Conversion rate / /------/--------------------/-------------/---- |
| third_down_rate_2025 | ✅ |  | **Answer:** The San Francisco 49ers had the best third‑down conversion rate in the 2025 regular season, converting **50.7 %** of their third‑down attempts.  **Supporting numbers**  / Team / Third‑down attempts / Conversi |
| fg_50_plus_2025 | ✅ |  | **Kickers with the most 50‑plus‑yard field goals in the 2025 regular season**  / Kicker / 50‑yard+ field goals made (2025 REG) / /--------/--------------------------------------/ / Will Reichard / 11 / / Chase McLaughlin |
| fg_50_plus_2025 | ✅ |  | **Answer:**   Three kickers tied for the most 50‑plus‑yard field goals in the 2025 regular season, each with **11** made kicks.  / Kicker (2025) / 50‑yard+ Field Goals Made / /---------------/---------------------------/ |
| red_zone_tds_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most offensive touchdowns on plays that started inside the opponent’s 20‑yard line in the 2025 regular season, with **48 touchdowns**.  **Supporting data**  / Team (abbr.) / Of |
| red_zone_tds_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most offensive touchdowns on plays that started inside the opponent’s 20‑yard line in the 2025 regular season, with **48** such touchdowns.  **Supporting data**  / Team (abbr)  |
| oldest_qb_start_2025 | ✅ |  | **Oldest quarterback to start a regular‑season game in 2025:** **Philip Rivers** – **43 years old** at the start of the season.    / QB (team) / Age at season start / Weeks started (2025 REG) / /-----------/------------- |
| oldest_qb_start_2025 | ✅ |  | **Oldest quarterback to start a regular‑season game in 2025:** **Philip Rivers** – **43 years old** at the start of the season.  **Why:**    / QB (ID) / Age at start of 2025 season / 2025 REG starts / /---------/-------- |
