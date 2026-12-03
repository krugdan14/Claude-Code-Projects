# Eval: databricks-gpt-oss-120b final-v3 (20261203-005533)

Agent code: `nfl-agent/app`

**33/35 passed**

| Tier | Pass rate |
|---|---|
| 1 | 5/5 |
| 2 | 6/7 |
| 3 | 9/10 |
| 4 | 9/9 |
| 5 | 4/4 |

Median time 5.3s · 66 queries · 4 SQL errors

| Case | Result | Missing | Answer |
|---|---|---|---|
| lamar_2024_pass_tds | ✅ |  | **Lamar Jackson threw 41 passing touchdowns in the 2024 regular season.**  / Player / Team / Season / Passing TDs / /--------/------/--------/------------/ / Lamar Jackson / Baltimore Ravens / 2024 (REG) / 41 /  *The fig |
| allen_qb_2023_rush_yds | ✅ |  | **Josh Allen rushed for 524 yards in the 2023 regular season.**  / Player / Team / Season / Rushing Yards / /--------/------/--------/---------------/ / Josh Allen / Buffalo Bills / 2023 / 524 /  *The figure comes from t |
| sb_2020_result | ✅ |  | **Super Bowl LV (2020 season) winner:** Tampa Bay Buccaneers – 31 points to Kansas City Chiefs 9.  / Season / Game / Winner / Loser / Score / /--------/------/--------/-------/-------/ / 2020 / Super Bowl (SB) / Tampa Ba |
| niners_2019_total_wins | ✅ |  | **The San Francisco 49ers won 15 games in the 2019 season (13 regular‑season wins + 2 playoff wins).**  / Season / Season Type / Wins / /--------/-------------/------/ / 2019   / Regular Season / 13 / / 2019   / Playoffs |
| mahomes_injury | ✅ |  | **No – Patrick Mahomes is not listed as injured.**    / Player / Team / Position / Report Week / Game Status / Practice Status / Injury / /--------/------/----------/------------/-------------/----------------/--------/  |
| rush_td_leader_2023 | ✅ |  | **Leader:** Raheem Mostert – 18 rushing touchdowns in the 2023 regular season.  / Player / Rushing TDs (2023 REG) / /--------/-----------------------/ / Raheem Mostert / **18** / / Jalen Hurts / 15 / / Josh Allen / 15 /  |
| wr_playoff_yds_2025 | ✅ |  | **Answer:** Puka Nacua recorded the most receiving yards of any wide receiver in the 2025 playoffs, finishing with **332 receiving yards**.  **Supporting data (2025 postseason, wide receivers):**  / Player (display name) |
| most_points_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most points in the 2025 regular season, with **518 points**.  **Supporting data**  / Team / Points Scored (2025 REG) / /------/--------------------------/ / Los Angeles Rams /  |
| fewest_allowed_2025 | ✅ |  | **Answer:** The Seattle Seahawks allowed the fewest points in the 2025 regular season, giving up **292 points**.  **Supporting data**  / Season / Team / Points Allowed / /--------/------/----------------/ / 2025 (REG) /  |
| sack_leader_2025 | ✅ |  | **Leader:** Myles Garrett (Cleveland Browns) – **23.0 sacks** in the 2025 regular season.  / Player / Team / Sacks (2025 REG) / /--------/------/-----------------/ / Myles Garrett / Cleveland Browns / 23.0 /  *The figure |
| ypc_leader_2025 | ✅ |  | **De’Von Achane (Miami Dolphins) posted the highest yards‑per‑carry among running backs with 150 + carries in the 2025 regular season.**  / Player / Team / Carries / Rushing Yards / Yards / Carry / /--------/------/----- |
| single_game_pass_yds_2024 | ❌ | name=Kirk Cousins | **Most passing yards in a single regular‑season game (2024):** **K. Cousins – 509 yards**  / Player / Yards / Team / Opponent / Week / /--------/-------/------/----------/------/ / K. Cousins / 509 / Atlanta Falcons / Ta |
| bills_close_games | ✅ |  | **Buffalo Bills regular‑season record in games decided by 3 points or fewer (2020‑2026): 16 wins – 13 losses (0 ties).**  / Season range / Games ≤ 3‑point margin / Wins / Losses / Ties / /--------------/----------------- |
| most_improved_2025 | ✅ |  | **Team with the biggest regular‑season win increase (2024 → 2025):** New England Patriots – **+10 wins**  / Team (abbr.) / Team name / Wins 2024 / Wins 2025 / Improvement / /--------------/-----------/----------/-------- |
| qb_wins_vs_kc | ✅ |  | **Josh Allen – 6 wins as a starter against the Kansas City Chiefs (2018‑present, including playoffs).**  / Quarterback / Wins vs. KC (2018‑present) / /-------------/----------------------------/ / Josh Allen / **6** / /  |
| mahomes_playoff_record | ✅ |  | **Patrick Mahomes’ career playoff record as a starter:** **17 wins – 4 losses** (0 ties)    / Metric / Value / /--------/-------/ / Playoff games started / 21 / / Wins as starter / 17 / / Losses as starter / 4 / / Ties / |
| chase_vs_ravens | ✅ |  | **Ja Marr Chase has 1,350 career receiving yards against the Baltimore Ravens, accumulated over 12 games (regular season + playoffs).**  / Opponent / Receiving Yards / Games Played / /----------/----------------/-------- |
| saquon_100yd_2024 | ✅ |  | **Saquon Barkley had 14 games with 100 + rushing yards in the 2024 season (regular season + playoffs).**  / Season / Season type / Weeks with 100+ rushing yards / /--------/-------------/------------------------------/ / |
| ot_games_2024 | ✅ |  | **Answer:** There were **16** regular‑season games that went to overtime in the 2024 season.  **Supporting data**  / Season / Game Type / Overtime Games / /--------/-----------/----------------/ / 2024   / Regular   / 16 |
| home_win_pct_2024 | ✅ |  | **53.3 %** of regular‑season games in the 2024 season were won by the home team (rounded to one decimal place).  / Season / Game type / Home wins / Total games / Home‑win % / /--------/-----------/-----------/----------- |
| big_fav_upsets_2025 | ❌ | upsets=17 | **Answer:** In the 2025 regular season, a team that was favored by 7 points or more lost outright in **18** games.  **Supporting numbers**  / Description / Count / /-------------/-------/ / Games where the favorite was f |
| lions_one_score_2025 | ✅ |  | **Detroit Lions 2025 regular‑season record in one‑score games (≤ 8 points): 3‑5‑0**  / Wins / Losses / Ties / Total one‑score games / /------/--------/------/-----------------------/ / 3 / 5 / 0 / 8 /  The Lions played e |
| drafted_2025_rushers | ✅ |  | **Top rushers in the 2026 regular season who were drafted in 2025**  / Rank / Player / Team / Rushing yards (2026) / /------/--------/------/----------------------/ / 1 / Ollie Gordon II / Miami Dolphins / 673 / / 2 / Om |
| lions_4th_down_2025 | ✅ |  | **Detroit Lions fourth‑down attempts in 2025 (regular season):** 31 attempts, with 18 successful conversions – a **58.1 %** conversion rate.  / Season / Team / Fourth‑down attempts / Conversions / Conversion % / /------- |
| most_4th_attempts_2025 | ✅ |  | **Answer:** The New York Jets attempted the most fourth‑down “went for it” plays in the 2025 regular season, with **41 attempts**.  **Supporting data**  / Team (full name) / Fourth‑down attempts (2025 REG) / /----------- |
| third_down_epa_2025 | ✅ |  | **Jordan Love had the highest EPA per third‑down dropback among quarterbacks with at least 100 third‑down dropbacks in the 2025 regular season.**    / Quarterback / 2025 Third‑down Dropbacks / Total EPA on Third‑down Dro |
| third_down_rate_2025 | ✅ |  | **San Francisco 49ers** had the highest third‑down conversion rate in the 2025 regular season, converting **50.48 %** of their third‑down attempts.    / Team (abbr.) / Team (full name) / Third‑down attempts / Conversions |
| fg_50_plus_2025 | ✅ |  | **Answer:**   Three kickers tied for the most 50‑plus‑yard field goals in the 2025 regular season, each with **11** made kicks.  / Kicker (team) / 50‑yard+ FG Made (2025 REG) / /---------------/-------------------------- |
| red_zone_tds_2025 | ✅ |  | **Answer:** The Los Angeles Rams scored the most offensive touchdowns on plays that began inside the opponent’s 20‑yard line in the 2025 regular season, with **48** such touchdowns.  **Supporting data**  / Team (2025 REG |
| position_scoring_vs_ten_2026 | ✅ |  | **Answer:** Wide receivers and running backs are tied for the most touchdowns scored against the 2026 Tennessee Titans, each accounting for **12 total touchdowns**.    When breaking the tie with fantasy points (PPR), wid |
| oldest_qb_start_2025 | ✅ |  | **Oldest quarterback to start a regular‑season game in 2025:** **Philip Rivers** (Indianapolis Colts), **43 years old** at the start of the season.    *He led the list, with the next‑oldest QBs being Aaron Rodgers (41) a |
| next_game_win_prob_kc | ✅ |  | **Answer:** The Kansas City Chiefs are the more‑likely winner of their next game, with a win probability of **52.4 %**.  **Supporting numbers**  / Game (Week 13, 2026) / Home team / Away team / Favorite / Away win % / /- |
| next_game_spread_buf | ✅ |  | **The Buffalo Bills are favored by 9.5 points in their next game.**    / Season / Week / Home Team / Away Team / Favorite / Points Favored By / /--------/------/-----------/-----------/----------/-------------------/ / 2 |
| next_game_td_scorer_det | ✅ |  | **Most likely Detroit Lions scorer:** **Jahmyr Gibbs** (running back) – estimated 70.2 % chance to score a touchdown in the Lions’ next game.    / Player / Position / Est. TD % / Season TDs / /--------/----------/------- |
| next_game_out_kc | ✅ |  | **Kansas City Chiefs players listed as **`Out`** for their next game (Week 13 of the 2026 season):**  / Player / Position / Injury reported / /--------/----------/-----------------/ / Trey Smith / Guard (G) / Ankle / / J |
