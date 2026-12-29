from build_semantic_sessions_v3 import OUTPUTS, main


if __name__ == "__main__":
    main(
        boundary_refinement_path=OUTPUTS / "DOLOS_independent_session_boundary_refinements_v4.csv",
        output_suffix="v4_semantic_boundaries",
    )
