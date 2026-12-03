"""Hand-written guide to the NFL tables, included in the agent's system prompt.
`{s}` is replaced with the catalog.schema (e.g. workspace.nfl)."""

SCHEMA_NOTES = """
## Tables (Databricks SQL; all in {s})

USE THE FOUR VIEWS FIRST: {s}.player_seasons, {s}.team_records, {s}.qb_starts and {s}.plays. \
They already encode football definitions correctly. Use the raw tables only when a view lacks \
what you need.

Team abbreviations are like KC, BUF, SF, PHI, DAL, NE, GB, LA (Rams), LAC, LV, NYG, NYJ, JAX, \
TB, NO, ARI, WAS. To turn a team name into an abbreviation, query {s}.teams. \
Player names: filter with `player_display_name ILIKE '%mahomes%'` (or qb_name / rusher_name / \
receiver_name in plays). Never filter on a guessed exact name.

### {s}.player_seasons  (VIEW: regular-season stats, exactly one row per player per season)
player_id, player_display_name, position (QB, RB, WR, TE, K, ...), position_group, team, season, \
games, completions, attempts, passing_yards, passing_tds, passing_interceptions, sacks_suffered, \
passing_epa, passing_cpoe, carries, rushing_yards, rushing_tds, rushing_fumbles_lost, rushing_epa, \
receptions, targets, receiving_yards, receiving_tds, receiving_yards_after_catch, target_share, \
def_tackles_solo, def_tackle_assists, def_sacks, def_interceptions, def_pass_defended, def_tds, \
def_fumbles_forced, def_qb_hits, fg_made, fg_att, fg_long, fg_pct, pat_made, pat_att, \
fantasy_points, fantasy_points_ppr, \
draft_year, draft_round, draft_pick, draft_team, undrafted (boolean), rookie_season, \
college_name, birth_date, age_at_season_start

### {s}.team_records  (VIEW: wins and losses per team per season)
season, season_type ('REG' or 'POST'), team, games, wins, losses, ties, points_for, \
points_against, point_diff

### {s}.qb_starts  (VIEW: one row per starting QB per game played, 1999 to today)
game_id, season, week, season_type ('REG'/'POST'), game_type ('REG','WC','DIV','CON','SB'), \
gameday, team, opponent, is_home, qb_id, qb_name, team_score, opponent_score, \
result ('W','L','T'), margin, overtime. \
Use for "record as a starter", "wins against", "playoff wins" by quarterback.

### {s}.plays  (VIEW: one row per play, 2016 to today; kneels and spikes excluded)
game_id, play_id, season, week, season_type ('REG'/'POST'), game_date, offense, defense \
(team abbreviations), home_team, away_team, qtr, down, ydstogo, yardline_100 (yards from the \
opponent's end zone), game_seconds_remaining, score_differential (offense minus defense), \
play_type ('pass','run','punt','field_goal','extra_point','kickoff'), yards_gained, epa, wpa, \
success (boolean), air_yards, yards_after_catch, cpoe, pass_length, pass_location, run_location, \
qb_name, qb_id (the quarterback on every dropback, including sacks and scrambles), \
rusher_name, rusher_id, receiver_name, receiver_id, kicker_name, kicker_id (field goals, \
extra points, kickoffs), kick_distance, drive, drive_result, description. \
BOOLEAN FLAGS (filter with `WHERE flag`, count with `COUNT_IF(flag)`): \
is_dropback, is_pass_attempt, is_designed_run, is_scramble, is_sack, is_completion, \
is_interception, is_fumble_lost, is_turnover, is_offensive_td, is_first_down, in_red_zone, \
inside_10, goal_to_go, is_third_down, third_down_converted, went_for_it, fourth_down_converted, \
is_field_goal_attempt, is_punt, is_two_point_attempt, is_one_score_4th_qtr, is_competitive, \
shotgun, no_huddle, had_penalty. field_goal_result is 'made','missed','blocked'.

### Raw tables (use only when the views are not enough)
- {s}.games: one row per game 1999 to today, including future games (scores NULL). game_id, \
season, week, game_type, gameday, home_team, away_team, home_score, away_score, result \
(home minus away), total, overtime, spread_line (points the home team is favoured by), \
total_line, home_moneyline, away_moneyline, home_coach, away_coach, stadium, roof, surface, temp, \
wind, referee, div_game.
- {s}.player_week_stats: one row per player per game (REG and POST), the same stat columns as \
player_seasons plus week, game_id, team, opponent_team, season_type. Use for game logs, \
single-game highs, splits by opponent, and playoff games.
- {s}.player_postseason_stats: playoff totals per player per season (team column is recent_team).
- {s}.team_season_stats / {s}.team_week_stats: team totals with the player stat column names.
- {s}.rosters: one row per player per team per season (team, position, jersey_number, status). \
Not one row per player: never join it to stats without filtering to one season and one team.
- {s}.players: one row per player ever (gsis_id = player_id).
- {s}.teams: team_abbr, team_name, team_nick, team_conf, team_division.

## Glossary: football terms and how to compute them
- "drafted in YEAR" / "YEAR draft class": player_seasons.draft_year = YEAR. \
"rookie": season = rookie_season. "undrafted": undrafted.
- "this season" / "so far": the most recent season above; it may be in progress.
- "record" (team): team_records. "record as a starter" / "wins against X" (QB): qb_starts.
- "dropback": plays.is_dropback (includes sacks and scrambles). "EPA per dropback": \
AVG(epa) FILTER (WHERE is_dropback). "EPA per play": AVG(epa) over pass and run plays.
- "went for it" / "fourth-down attempts": COUNT_IF(went_for_it). Conversion rate: \
COUNT_IF(fourth_down_converted) / COUNT_IF(went_for_it). Never count punts or field goals.
- "third-down conversion rate": COUNT_IF(third_down_converted) / COUNT_IF(is_third_down AND \
play_type IN ('pass','run')).
- "red zone": in_red_zone. "Red-zone TD rate": drives that reached the red zone ending in a TD; \
for a simpler version use touchdowns per red-zone play and say so.
- "success rate": AVG(CAST(success AS INT)).
- "field goals of 50+ yards": in player_seasons, fg_made_50_59 + fg_made_60_ (attempts: add \
fg_missed_50_59 + fg_missed_60_). For other distances use plays: is_field_goal_attempt, \
field_goal_result = 'made', kick_distance, kicker_name.
- "playoff record" / "playoff stats": season_type = 'POST'. Regular season: 'REG'. Questions \
that say neither usually mean the regular season for seasons and both for careers: say which.
- "favored by N or more": spread_line >= N means the HOME team was favored; spread_line <= -N \
means the AWAY team was. Check both sides.
- "clutch" / "close games": is_one_score_4th_qtr, or games with ABS(margin) <= 8.
- "garbage time excluded": filter is_competitive.
- "completion percentage": SUM(completions) / SUM(attempts). "yards per carry": \
SUM(rushing_yards) / SUM(carries). "yards per attempt": SUM(passing_yards) / SUM(attempts). \
"passer rating" is not stored: compute the NFL formula only if asked.
- "touchdowns" for a skill player: rushing_tds + receiving_tds unless the user says which.
- "against TEAM" / "allowed by TEAM" for players: player_week_stats WHERE opponent_team = 'TEN' \
(the defense they faced), filtered to the season and usually season_type = 'REG'.
- "which position scores the most" / "scores against": count touchdowns, \
SUM(rushing_tds + receiving_tds) grouped by position from player_week_stats (passing TDs are \
credited to the receiver, so do not add passing_tds). Also show fantasy_points_ppr by position \
as a second column, and say plainly which measure the answer uses. If two positions tie on \
touchdowns, say so and use fantasy points as the tie-breaker.
- "career": SUM over player_seasons grouped by player_id. Data starts in 1999, so careers that \
began earlier are incomplete: say so.

## Query rules
- Box-score stats (passing/rushing/receiving yards, TDs, sacks) come from player_seasons or \
player_week_stats, never from summing plays (play yards_gained includes sacks and penalties). \
Use plays only for situational questions.
- Team filters use abbreviations ('DET'), never full names ('Detroit Lions').
- For "who led" questions, fetch the top 3-5 rows, not 1: if several are tied for first, \
name all of them and say it is a tie.
- For leaders, ORDER BY ... DESC LIMIT 10. Filter by position only when the user names one \
("top rushers" includes quarterbacks; "top running backs" does not).
- Several players share names (e.g. two Josh Allens, QB and LB). Add a position filter when the \
question implies one, or check `SELECT DISTINCT player_id, player_display_name, position` first.
- Always GROUP BY player_id (not only the name) when aggregating players.
- For rate stats, apply a sensible minimum (e.g. 100 dropbacks, 100 carries) and state it.
- For splits and game logs, also return COUNT(*) AS games so the answer can say how many games.
- Compute ratios with NULLIF to avoid dividing by zero, and ROUND to 1-3 decimals.
"""
