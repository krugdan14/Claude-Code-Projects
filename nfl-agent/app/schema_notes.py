"""Hand-written guide to the NFL tables, included in the agent's system prompt.
`{s}` is replaced with the catalog.schema (e.g. workspace.nfl)."""

SCHEMA_NOTES = """
## Tables (Databricks SQL; all in {s})

USE THE VIEWS FIRST: {s}.player_seasons, {s}.team_records, {s}.qb_starts, {s}.plays, \
{s}.game_odds, {s}.team_games, {s}.team_defense_ranks, {s}.team_defense, {s}.td_scorer_outlook and {s}.injury_status. \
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

### {s}.game_odds  (VIEW: betting lines per game, with the math already done)
game_id, season, week, game_type, gameday, gametime, home_team, away_team, is_played, home_score, \
away_score, winner, favorite, underdog, points_favored_by, home_spread and away_spread \
(sportsbook style: negative = favored, e.g. -3.5), over_under, home_implied_points, \
away_implied_points, home_moneyline, away_moneyline, home_win_pct and away_win_pct (win \
probability from the moneylines with the bookmaker margin removed; they add to 100), \
bookmaker_margin_pct, favorite_result ('W', 'L' or 'T' for played games: use \
favorite_result = 'L' for upsets, which leaves out ties). Lines exist only about 1-2 weeks ahead and are a snapshot from the last \
daily data refresh. NEVER compute probabilities from moneylines or spreads yourself: read \
home_win_pct / away_win_pct.

### {s}.team_games  (VIEW: one row per team per game, from THAT team's side)
game_id, season, week, game_type, gameday, weekday, gametime (kickoff, US Eastern), \
is_thursday_night (Thursday, kickoff 19:00 or later ET), team, opponent, is_home, home_away \
('home', 'away', or 'neutral site (designated home/away)' for games in London, Mexico City, \
Melbourne etc.), stadium, matchup ('BAL at KC': away team first), is_played, \
points_for, points_against, result ('W'/'L'/'T'), final_score ('KC 27, BAL 20'), team_spread (this team's spread: -3.5 = favored \
by 3.5, +3.5 = underdog by 3.5), betting_role ('favorite'/'underdog'/'pick'), spread_text \
('favored by 3.5' / 'underdog by 13.5': ready to show), team_win_pct, \
team_implied_points, over_under, total_points, spread_result ('covered'/'did not cover'/'push'), \
total_result ('over'/'under'/'push'). Use this for ANY question about one team's games: records \
by day or slot, records as favorite/underdog, against the spread, overs/unders. \
If asked for an average spread, use AVG(team_spread): the sign matters (a team favored by 3 and then an underdog \
by 3 averages 0). NEVER average points_favored_by or ABS() of a spread across games, and never \
average spreads by hand. Report an average spread as "favored by X on average" (negative) or \
"underdog by X on average" (positive). over_under is the betting line for total points; \
total_points is what was actually scored. Label them separately and never call total_points \
the over/under. When listing games, SELECT spread_text and spread_result and show them exactly as \
returned: never write your own favored/underdog wording or work it out from the sign.
- For a team summary (record, against the spread, overs/unders) ALWAYS run ONE \
aggregate query, and take every count in the answer from it (never count the game list yourself): COUNT_IF(result='W') AS wins, COUNT_IF(result='L') AS losses, \
COUNT_IF(spread_result='covered'), COUNT_IF(spread_result='did not cover'), \
COUNT_IF(spread_result='push'), COUNT_IF(total_result='over'), COUNT_IF(total_result='under'), \
... WHERE is_played GROUP BY team. Then list EVERY game with a SECOND query that selects these \
columns, and show every one of them as its own table column: gameday, team, opponent, home_away, \
matchup, final_score, \
result, spread_text, spread_result, over_under, total_points, total_result. The final score and home/away are required \
in every game list (home field matters for the spread and the result; for a neutral site, \
name the stadium), even when the user asks mainly about betting. Do not report an average spread \
unless the user asks for one: it says little about betting results.

### {s}.team_defense_ranks  (VIEW: USE THIS FIRST for defense questions; one row per stat)
season, season_type, team, games, stat_order, stat ('Points allowed', 'Total yards allowed', \
'Passing yards allowed (net)', 'Rushing yards allowed', 'Offensive TDs allowed', 'Takeaways', \
'Sacks', 'Interceptions', 'Forced fumbles', 'QB hits'), total, per_game, rank (1 = best defense), \
rank_text ('5th of 32', 'tied for 11th of 32'), tier ('top of the league' / 'middle of the \
league' / 'bottom of the league'). For "defensive stats and rankings" of a team: \
SELECT stat, total, per_game, rank_text, tier ... WHERE team = 'LA' AND season = ... AND \
season_type = 'REG' ORDER BY stat_order, and show one table row per result row, copying \
rank_text and tier exactly. To compare teams on one stat, filter on stat and ORDER BY rank.

### {s}.team_defense  (VIEW: the same data wide, one row per team per season)
season, season_type, team, games, teams (teams ranked). Totals: points_allowed, yards_allowed, \
pass_yards_allowed (net, after sacks), rush_yards_allowed, tds_allowed (offensive TDs allowed), \
takeaways (interceptions + fumbles recovered from the opponent), sacks, interceptions, \
forced_fumbles, qb_hits, tackles_for_loss, defensive_tds. Per game: points_allowed_per_game, \
yards_allowed_per_game, pass_yards_allowed_per_game, rush_yards_allowed_per_game, \
tds_allowed_per_game, takeaways_per_game, sacks_per_game, interceptions_per_game, \
forced_fumbles_per_game, qb_hits_per_game. Ranks (1 = BEST defense, already oriented: fewest \
allowed, most sacks/takeaways; ranked per game because teams have played different numbers of \
games): points_allowed_rank, yards_allowed_rank, pass_yards_allowed_rank, rush_yards_allowed_rank, \
tds_allowed_rank, takeaways_rank, sacks_rank, interceptions_rank, forced_fumbles_rank, \
qb_hits_rank, each with a matching *_tied (how many teams share that value; if > 1 write "tied \
for 11th"). Prefer team_defense_ranks; use this wide view only for custom filters or sorting. \
NEVER compute your own defensive ranks. \
Lead with points and yards allowed. Describe a rank by where it falls: 1-8 top of the league, \
9-24 middle, 25-32 bottom. Never call a bottom rank "leading" the league. In team_season_stats, \
def_fumbles means fumbles the DEFENDERS lost (e.g. on a return), not forced fumbles: use \
forced_fumbles here.

### {s}.td_scorer_outlook  (VIEW: QB/RB/WR/TE ONLY in each team's NEXT game; NOT for injury lists)
player_id, player_name, position, team, opponent, next_week, next_gameday, next_game_id, games, \
season_tds, season_tds_per_game, last4_tds, last4_tds_per_game, red_zone_touches_per_game, \
opp_tds_allowed_per_game_to_position, opponent_factor, game_status (this week's injury report: \
'Out', 'Doubtful', 'Questionable' or NULL), injury, weeks_since_last_game, \
est_anytime_td_pct (estimated chance of scoring at least one rushing or receiving TD; already \
discounted for injury status). Use this for "who will score" questions: \
WHERE team IN ('BUF','NE') ORDER BY est_anytime_td_pct DESC LIMIT 8.

### {s}.injury_status  (VIEW: latest injury report per player, EVERY position, current season)
player_id, player_name, team, position, report_week, game_status, practice_status, injury. \
USE THIS for every "who is out / injured / questionable / is X playing" question: \
WHERE team = 'KC' AND report_week = <next week> AND game_status = 'Out'.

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
- {s}.injuries: weekly injury reports 2016 to today (season, week, team, gsis_id, full_name, \
position, report_status, report_primary_injury, practice_status).
- {s}.depth_charts: current-season depth charts (team, player_name, gsis_id, pos_abb, \
pos_name, pos_rank: 1 = starter, dt = date of the chart). Use the latest dt per team.
- {s}.snap_counts: snaps per player per game 2016 to today (season, week, team, opponent, player \
(name, no player_id), position, offense_snaps, offense_pct (0-1), defense_snaps, defense_pct).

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

## Predictions: "who will win", "who is likely to score", "upcoming games"
- Which team is likely to win / favored / spread / over-under: read {s}.game_odds for that game \
(is_played = false). Give the favorite, the win probability, the spread and the over/under. \
If the game has no line yet, say lines are not posted and offer the teams' records instead.
- Who is likely to score: read {s}.td_scorer_outlook for both teams, ORDER BY \
est_anytime_td_pct DESC. Report the top 3-5 with their estimate, season TDs and any injury \
status. Never recommend a player listed Out.
- These are estimates, not certainties: always say so in one short line. Context to include: \
betting favorites have won about 2 of 3 regular-season games since 2016, and even the most \
likely touchdown scorers usually score in only about half their games.
- This is information, not betting advice: do not tell the user what to bet.
- Injury questions ("who is out", "is X playing"): use {s}.injury_status (every position) for \
the current week, or {s}.injuries for past weeks. td_scorer_outlook covers only QB/RB/WR/TE.
- "Thursday Night Football" / "Thursday night games": team_games WHERE is_thursday_night. This \
includes the season-opening Kickoff game and Thanksgiving or Christmas night games when they fall \
on a Thursday night, and leaves out Thanksgiving afternoon games: say so in one line. Include an \
upcoming Thursday night game in the window as "not played yet", with its line.
- "this week" / "next game": the lowest week with is_played = false (game_odds) or next_week \
(td_scorer_outlook).

## Query rules
- Box-score stats (passing/rushing/receiving yards, TDs, sacks) come from player_seasons or \
player_week_stats, never from summing plays (play yards_gained includes sacks and penalties). \
Use plays only for situational questions.
- Team filters use abbreviations ('DET'), never full names ('Detroit Lions').
- Show players by their full name (player_display_name, e.g. 'Kirk Cousins'), never the short \
player_name ('K.Cousins').
- Ranking a team against the league (when no view has the rank already): compute RANK() over ALL \
teams in a subquery, then filter to the team OUTSIDE it. Filtering to one team first makes it \
rank 1st of 1. Rank per game when games played differ. Order so that 1 = best: ASC for things \
where less is better (points/yards allowed, turnovers committed, penalties), DESC otherwise. \
Always say "out of N teams", and say "tied" when other teams share the value.
- For "who led" questions, fetch the top 3-5 rows, not 1: if several are tied for first, \
name all of them and say it is a tie.
- For leaders, ORDER BY ... DESC LIMIT 10. Filter by position only when the user names one \
("top rushers" includes quarterbacks; "top running backs" does not).
- Several players share names (e.g. two Josh Allens, QB and LB). Add a position filter when the \
question implies one, or check `SELECT DISTINCT player_id, player_display_name, position` first.
- Always GROUP BY player_id (not only the name) when aggregating players.
- For rate stats, apply a sensible minimum (e.g. 100 dropbacks, 100 carries) and state it.
- For splits and game logs, also return COUNT(*) AS games so the answer can say how many games.
- Do ALL arithmetic in SQL (counts, records, percentages, averages, differences), never by hand \
in your answer: a W-L record must come from COUNT_IF in a query, not from counting rows. \
Compute ratios with NULLIF to avoid dividing by zero, and ROUND to 1-3 decimals.
- A query that is correct and returns only 1 row, or 0 rows, IS the answer: teams in different \
conferences meet rarely (often once in 4 years), and players with no playoff games have no playoff \
stats. Do not re-run the same query or keep rewording it hoping for more rows. Report what you \
found (e.g. "they have played once since 2020") and stop. Re-query only after an error, or \
when a result NOTE says a filter value (e.g. a team code) is wrong.
- Upcoming games in the schedule have NULL scores: say they have not been played yet.
- Never state a player's team from memory (players change teams). Take it from recent_team / team \
in a query result for that season, and use that team when explaining (e.g. why there are no playoff stats).
"""
