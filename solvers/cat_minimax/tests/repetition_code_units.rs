use cat_minimax::codes::RepetitionCatCode;

#[test]
fn test_physical_qubits_per_logical_distance_zero() {
    let result = RepetitionCatCode::physical_qubits_per_logical(0);
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), "distance must be >= 1");
}

#[test]
fn test_physical_qubits_per_logical_distances_1_2_3() {
    assert_eq!(RepetitionCatCode::physical_qubits_per_logical(1).unwrap(), 1);
    assert_eq!(RepetitionCatCode::physical_qubits_per_logical(2).unwrap(), 3);
    assert_eq!(RepetitionCatCode::physical_qubits_per_logical(3).unwrap(), 5);
}

#[test]
fn test_physical_qubits_per_logical_even_distance_accepted() {
    let result = RepetitionCatCode::physical_qubits_per_logical(4);
    assert!(result.is_ok());
    assert_eq!(result.unwrap(), 7);
}
