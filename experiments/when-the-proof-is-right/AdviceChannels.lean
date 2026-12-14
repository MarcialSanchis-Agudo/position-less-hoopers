-- Standalone independent audit. Lean 4.8.0, standard prelude only.
-- Each latent state is equally likely. Integer mass units are 1/80.
namespace AdviceChannels
inductive Law where
  | relay | invert | draw | halfFair | halfFixed (fallback : Bool)
  deriving DecidableEq, Repr
def desk : List Bool := [false, true]
def emit (law : Law) (seen scan coin randomDesk : Bool) : Bool :=
  let input := if seen then scan else randomDesk
  match law with
  | .relay => input
  | .invert => !input
  | .draw => randomDesk
  | .halfFair => if coin then input else randomDesk
  | .halfFixed d => if coin then input else d

def mass (law : Law) (seen truth said : Bool) : Nat :=
  desk.foldl (fun x scan =>
    desk.foldl (fun y coin =>
      desk.foldl (fun z randomDesk =>
        z + if emit law seen scan coin randomDesk == said
            then (if scan == truth then 9 else 1) else 0
      ) y
    ) x
  ) 0

def pair (law : Law) (seen said : Bool) : Nat × Nat :=
  (mass law seen said said, mass law seen (!said) said)

theorem normalized (law : Law) (seen truth : Bool) :
    mass law seen truth false + mass law seen truth true = 40 := by
  cases law <;> cases seen <;> cases truth <;> first | decide | rename_i f; cases f <;> decide

theorem original_private (said : Bool) :
    pair .relay true said = (36,4) ∧ pair .invert true said = (4,36)
    ∧ pair .draw true said = (20,20) := by cases said <;> decide

theorem original_public (said : Bool) :
    pair .relay false said = (20,20) ∧ pair .invert false said = (20,20)
    ∧ pair .draw false said = (20,20) := by cases said <;> decide

theorem equal_accuracy (fallback : Bool) :
    mass .halfFair true false false + mass .halfFair true true true = 56
    ∧ mass (.halfFixed fallback) true false false + mass (.halfFixed fallback) true true true = 56 := by
  cases fallback <;> decide

theorem mixed_posteriors (said : Bool) :
    pair .halfFair true said = (28,12)
    ∧ pair (.halfFixed said) true said = (38,22)
    ∧ pair (.halfFixed (!said)) true said = (18,2) := by cases said <;> decide

inductive Act where | follow | check | opposite deriving DecidableEq
-- All conditional losses have common scaling 5 * P(report) in mass units.
def scaledLoss (m : Nat × Nat) (a : Act) : Nat :=
  match a with
  | .follow => 5*m.2
  | .check => m.1+m.2
  | .opposite => 5*m.1

def uniquelyBest (m : Nat × Nat) (a : Act) : Prop :=
  (a ≠ .follow → scaledLoss m a < scaledLoss m .follow) ∧
  (a ≠ .check → scaledLoss m a < scaledLoss m .check) ∧
  (a ≠ .opposite → scaledLoss m a < scaledLoss m .opposite)
instance (m : Nat × Nat) (a : Act) : Decidable (uniquelyBest m a) := by
  unfold uniquelyBest; infer_instance

theorem actions (said : Bool) :
    uniquelyBest (pair .relay true said) .follow ∧ uniquelyBest (pair .invert true said) .opposite
    ∧ uniquelyBest (pair .draw true said) .check ∧ uniquelyBest (pair .relay false said) .check
    ∧ uniquelyBest (pair .invert false said) .check ∧ uniquelyBest (pair .draw false said) .check
    ∧ uniquelyBest (pair .halfFair true said) .check
    ∧ uniquelyBest (pair (.halfFixed said) true said) .check
    ∧ uniquelyBest (pair (.halfFixed (!said)) true said) .follow := by cases said <;> decide

#print axioms normalized
#print axioms original_private
#print axioms original_public
#print axioms equal_accuracy
#print axioms mixed_posteriors
#print axioms actions
end AdviceChannels
