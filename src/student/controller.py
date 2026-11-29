"""TODO: select one public action from each immutable world observation."""
import heapq

from src.api import Position, WorldAction, WorldActionType, WorldSnapshot


class AgentController:
    """A new controller is constructed for each run; arrival still needs EXIT."""

    def __init__(self) -> None:
        self.turn_count = 0

    @staticmethod
    def _patrol_position(patrol, turn):
        # The patrol moves once per accepted action, so its phase at `turn` is
        # purely a function of the schedule and the number of accepted actions.
        phase = (patrol.initial_phase + turn) % len(patrol.positions)
        return patrol.positions[phase]

    def _patrol_cells(self, state, turn):
        return [self._patrol_position(patrol, turn) for patrol in state.level.patrols]

    def _static_enemies(self, state):
        # Enemies that own a patrol are dynamic and cannot be engaged; only the
        # remaining static, undefeated enemies are clearable blockers.
        patrol_ids = {patrol.enemy_id for patrol in state.level.patrols}
        return [
            enemy for enemy in state.level.enemies
            if enemy.enemy_id not in state.defeated_enemy_ids
            and enemy.enemy_id not in patrol_ids
        ]

    def _plan(self, state):
        """Lowest-cost path over (position, turn, defeated) states.

        Every accepted action advances the patrol clock by one turn, so routes
        are planned against the *future* positions of each patrol, not just the
        current snapshot. Static enemies are entered by ENGAGEing them first
        (which costs one action plus the encounter penalty); patrols are never
        engaged — only timed around. Total cost is actions plus encounter
        penalties, matching the workbench's scoring. Returns a list of
        (action_type, target_id) steps, or None if the exit is unreachable.
        """
        limit = state.deadline_turn if state.deadline_turn is not None else state.max_turns
        start_defeated = frozenset(state.defeated_enemy_ids)
        static_enemies = self._static_enemies(state)
        start = (state.agent_position, state.turn, start_defeated)
        dist = {start: 0}
        previous = {start: None}
        pending = [(0, start)]
        goal = None
        moves = ((0, 1, WorldActionType.MOVE_EAST), (0, -1, WorldActionType.MOVE_WEST),
                 (1, 0, WorldActionType.MOVE_SOUTH), (-1, 0, WorldActionType.MOVE_NORTH))
        while pending:
            cost, current = heapq.heappop(pending)
            if current not in dist or cost > dist[current]:
                continue
            position, turn, defeated = current
            if position == state.level.exit:
                goal = current
                break
            if turn + 1 >= limit:
                continue
            patrol_now = self._patrol_cells(state, turn)
            patrol_next = self._patrol_cells(state, turn + 1)
            for step_row, step_column, action_type in moves:
                step = Position(position.row + step_row, position.column + step_column)
                if not state.level.terrain.is_traversable(step):
                    continue
                # The next tile must be clear now and clear right after the move
                # advances the patrol clock (otherwise the agent collides).
                if step in patrol_now or step in patrol_next:
                    continue
                # A static enemy cell is entered only after ENGAGEing it, so it
                # is not a plain-move destination.
                if any(enemy.enemy_id not in defeated and enemy.position == step
                       for enemy in static_enemies):
                    continue
                node = (step, turn + 1, defeated)
                if cost + 1 < dist.get(node, float("inf")):
                    dist[node] = cost + 1
                    previous[node] = (current, action_type, None)
                    heapq.heappush(pending, (cost + 1, node))
            # Staying put for one accepted action (ENGAGE / WAIT) is only safe if
            # no patrol is here now and none arrives afterwards.
            if position not in patrol_now and position not in patrol_next:
                for enemy in static_enemies:
                    if (enemy.enemy_id not in defeated
                            and abs(enemy.position.row - position.row)
                            + abs(enemy.position.column - position.column) == 1):
                        node = (position, turn + 1, defeated | {enemy.enemy_id})
                        step_cost = cost + 1 + enemy.encounter_penalty
                        if step_cost < dist.get(node, float("inf")):
                            dist[node] = step_cost
                            previous[node] = (current, WorldActionType.ENGAGE, enemy.enemy_id)
                            heapq.heappush(pending, (step_cost, node))
                if WorldActionType.WAIT in state.allowed_actions:
                    node = (position, turn + 1, defeated)
                    if cost + 1 < dist.get(node, float("inf")):
                        dist[node] = cost + 1
                        previous[node] = (current, WorldActionType.WAIT, None)
                        heapq.heappush(pending, (cost + 1, node))
        if goal is None:
            return None
        steps = []
        current = goal
        while current != start:
            current, action_type, target = previous[current]
            steps.append((action_type, target))
        steps.reverse()
        return steps

    def choose_action(self, state, agent_id) -> WorldAction:
        self.turn_count += 1
        position = state.agent_position
        # If we are standing on the exit tile, leave.
        if position == state.level.exit:
            return WorldAction(action_type=WorldActionType.EXIT)
        # Collect an uncollected artifact on this tile, as long as no patrol is
        # about to arrive on this cell after the collection advances the clock.
        for artifact in state.level.artifacts:
            if (artifact.artifact_id not in state.collected_artifact_ids
                    and artifact.position == position
                    and position not in self._patrol_cells(state, state.turn + 1)):
                return WorldAction(action_type=WorldActionType.COLLECT, target_id=artifact.artifact_id)
        plan = self._plan(state)
        if plan:
            action_type, target_id = plan[0]
            return WorldAction(action_type=action_type, target_id=target_id)
        return WorldAction.wait()
