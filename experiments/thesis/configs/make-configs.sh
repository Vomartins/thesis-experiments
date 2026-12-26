#!/bin/bash
# Generate linear solver configs from their names.  The name encodes every
# setting that differs from the base, so the same name always means the same
# content.  Generated files go next to this script and are committed.
#
# Usage: ./make-configs.sh NAME...   write <NAME>.json
#        ./make-configs.sh --all     write every config named in an
#                                    experiment.conf, remove unreferenced ones
#        ./make-configs.sh --check   fail if a committed config is stale,
#                                    unreferenced, or a duplicate of another
#
# Name grammar (fields separated by '_'):
#   syscpr_<smoother>_<coarse>_<well>_<outer>[_<flag>...]
#   cpr_<smoother>_<coarse>_<outer>[_<flag>...]
#   cprw_<smoother>_<coarse>_<outer>[_<flag>...]
#
#   syscpr is the full system (wells kept); cpr and cprw are the Schur-reduced
#   system (wells eliminated), cprw with the wells in the pressure stage.
#
#   smoother  dilu | ilu0 | paroverilu0     reservoir smoother and CPR fine smoother
#   coarse    amg | hypre | ilu0            CPR coarse solve (Dune AMG, Hypre
#                                           BoomerAMG on the accelerator's
#                                           device, or no AMG)
#   well      umfpack                       direct, host
#             cr                            block cyclic reduction (GPU only)
#             loop<p>m<N>                   N stationary sweeps with <p>
#             p2io<p>                       one application of <p>
#             <krylov><p>                   Krylov (bicgstab|gmres|fgmres), 20 it, tol 1e-3
#             with <p> = ilu0 | dilu
#   outer     <gmres|fgmres|bicgstab><N>    maxiter N (= restart for (f)gmres), tol 0.005
#   flags     ps0      CPR post_smooth = 0
#             addwells pressure stage on reservoir + wells (CPRW stage), syscpr only
#             rowsum   well_coarse_diagonal = row_sum, syscpr only
#             autodiag well_coarse_diagonal = auto (as CPRW: contract D for standard
#                      wells, row sum for multisegment wells), syscpr only
#             ident    identity coarse row for pressure-controlled wells (as CPRW), syscpr only
#             stage0  leading_well_solve (well solve before the pressure stage)
#             perwell  per_well_solve (one well solver per well)
#             v2       outer solver verbosity 2 (residual history in the log)
#             tol<x>   outer tolerance x instead of 0.005, e.g. tol1e-6
#
#   paper_<cpr|cprw|syscpr|syscprw>[_<well>][_stage0][_tol<x>][_maxit<N>]
#             the System-CPRW paper's configs (E. Ahmed), copied unchanged to
#             base/paper/: BiCGStab(20), tol 0.005, paroverilu0, Dune AMG,
#             UMFPACK well solve. syscpr = system_cpr.json, syscprw =
#             system_cprw.json; for these two only, <well> (as above, not
#             umfpack) replaces the well solve and stage0 adds a leading
#             well solve. tol<x> and maxit<N> set the outer tolerance and
#             iteration limit
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
BASE=${HERE}/base
EXPERIMENTS=$(dirname "${HERE}")

die() { echo "make-configs: $*" >&2; exit 1; }

# Print the well_solver JSON for well solve <well> (grammar above) of <name>.
well_solver() {
    local name=$1 well=$2
    case ${well} in
        umfpack)
            echo '{"maxiter": "20", "tol": "1e-3", "verbosity": "0", "solver": "umfpack",
                   "preconditioner": {"type": "ilu0", "relaxation": "1"}}' ;;
        cr) echo '{"verbosity": "0", "solver": "cyclic_reduction"}' ;;
        loop*m*)
            [[ ${well} =~ ^loop(ilu0|dilu)m([0-9]+)$ ]] || die "${name}: bad well solver '${well}'"
            echo "{\"maxiter\": \"${BASH_REMATCH[2]}\", \"tol\": \"1e-30\", \"verbosity\": \"0\",
                \"solver\": \"loopsolver\",
                \"preconditioner\": {\"type\": \"${BASH_REMATCH[1]}\", \"relaxation\": \"1\"}}" ;;
        p2io*)
            [[ ${well} =~ ^p2io(ilu0|dilu)$ ]] || die "${name}: bad well solver '${well}'"
            echo "{\"maxiter\": \"1\", \"tol\": \"1e-3\", \"verbosity\": \"0\",
                \"solver\": \"preconditioner2inverseoperator\",
                \"preconditioner\": {\"type\": \"${BASH_REMATCH[1]}\", \"relaxation\": \"1\"}}" ;;
        *)
            [[ ${well} =~ ^(bicgstab|gmres|fgmres)(ilu0|dilu)$ ]] ||
                die "${name}: unknown well solver '${well}'"
            local k=${BASH_REMATCH[1]/fgmres/flexgmres}
            echo "{\"maxiter\": \"20\", \"tol\": \"1e-3\", \"verbosity\": \"0\", \"solver\": \"${k}\",
                \"preconditioner\": {\"type\": \"${BASH_REMATCH[2]}\", \"relaxation\": \"1\"}}" ;;
    esac
}

# Print the jq program that turns the base into config <name>; the first line
# is the base file.
program() {
    local name=$1 prec smoother coarse well outer cpr i w
    local -a f
    IFS=_ read -ra f <<< "${name}"
    prec=${f[0]}
    case ${prec} in
        paper)
            [ ${#f[@]} -ge 2 ] || die "${name}: paper needs a method"
            case ${f[1]} in
                cpr|cprw) echo "${BASE}/paper/${f[1]}.json" ;;
                syscpr|syscprw) echo "${BASE}/paper/system_${f[1]#sys}.json" ;;
                *) die "${name}: unknown paper method '${f[1]}'" ;;
            esac
            for flag in "${f[@]:2}"; do
                case ${flag} in
                    tol*)
                        [[ ${flag} =~ ^tol([0-9.]+(e-?[0-9]+)?)$ ]] || die "${name}: bad flag '${flag}'"
                        echo "| .tol = \"${BASH_REMATCH[1]}\""; continue ;;
                    maxit*)
                        [[ ${flag} =~ ^maxit([0-9]+)$ ]] || die "${name}: bad flag '${flag}'"
                        echo "| .maxiter = \"${BASH_REMATCH[1]}\""; continue ;;
                esac
                [[ ${f[1]} == sys* ]] || die "${name}: flag '${flag}' not allowed for paper_${f[1]}"
                case ${flag} in
                    stage0) echo "| .preconditioner.leading_well_solve = \"true\"" ;;
                    umfpack) die "${name}: umfpack is already the paper's well solve" ;;
                    *) w=$(well_solver "${name}" "${flag}") || exit 1
                       echo "| .preconditioner.well_solver = ${w}" ;;
                esac
            done
            return ;;
        syscpr)
            [ ${#f[@]} -ge 5 ] || die "${name}: syscpr needs smoother_coarse_well_outer"
            cpr=.preconditioner.reservoir_solver.preconditioner
            smoother=${f[1]} coarse=${f[2]} well=${f[3]} outer=${f[4]} i=5 ;;
        cpr|cprw)
            [ ${#f[@]} -ge 4 ] || die "${name}: ${prec} needs smoother_coarse_outer"
            cpr=.preconditioner
            smoother=${f[1]} coarse=${f[2]} well="" outer=${f[3]} i=4 ;;
        *) die "${name}: unknown preconditioner '${prec}'" ;;
    esac
    echo "${BASE}/${prec}.json"

    case ${smoother} in
        dilu|ilu0|paroverilu0) ;;
        *) die "${name}: unknown smoother '${smoother}'" ;;
    esac
    [ "${prec}" = syscpr ] &&
        echo "| .preconditioner.reservoir_smoother.preconditioner.type = \"${smoother}\""
    echo "| ${cpr}.finesmoother.type = \"${smoother}\""

    case ${coarse} in
        amg|hypre|ilu0) echo "| ${cpr}.coarsesolver.preconditioner = \$coarse_${coarse}" ;;
        *) die "${name}: unknown coarse solver '${coarse}'" ;;
    esac

    if [ -n "${well}" ]; then
        w=$(well_solver "${name}" "${well}") || exit 1
        echo "| .preconditioner.well_solver = ${w}"
    fi

    [[ ${outer} =~ ^(gmres|fgmres|bicgstab)([0-9]+)$ ]] || die "${name}: bad outer solver '${outer}'"
    local s=${BASH_REMATCH[1]/fgmres/flexgmres} n=${BASH_REMATCH[2]}
    echo "| .solver = \"${s}\" | .maxiter = \"${n}\" | .tol = \"0.005\""
    if [ "${s}" = bicgstab ]; then
        echo "| del(.restart)"
    else
        echo "| .restart = \"${n}\""
    fi

    for flag in "${f[@]:i}"; do
        case ${flag} in
            ps0) echo "| ${cpr}.post_smooth = \"0\"" ;;
            v2) echo "| .verbosity = \"2\"" ;;
            tol*)
                [[ ${flag} =~ ^tol([0-9.]+(e-?[0-9]+)?)$ ]] || die "${name}: bad flag '${flag}'"
                echo "| .tol = \"${BASH_REMATCH[1]}\"" ;;
            addwells|rowsum|autodiag|ident|stage0|perwell)
                [ "${prec}" = syscpr ] || die "${name}: flag '${flag}' is syscpr only" ;;&
            addwells) echo "| ${cpr}.add_wells = \"true\"" ;;
            rowsum) echo "| .preconditioner.well_coarse_diagonal = \"row_sum\"" ;;
            autodiag) echo "| .preconditioner.well_coarse_diagonal = \"auto\"" ;;
            ident) echo "| .preconditioner.well_identity_on_pressure_control = \"true\"" ;;
            stage0) echo "| .preconditioner.leading_well_solve = \"true\"" ;;
            perwell) echo "| .preconditioner.per_well_solve = \"true\"" ;;
            *) die "${name}: unknown flag '${flag}'" ;;
        esac
    done
}

# generate <name> <out-file>
generate() {
    local prog base
    prog=$(program "$1") || exit 1
    base=$(head -n1 <<< "${prog}")
    jq --argjson coarse_amg "$(cat "${BASE}/coarse_amg.json")" \
       --argjson coarse_hypre "$(cat "${BASE}/coarse_hypre.json")" \
       --argjson coarse_ilu0 "$(cat "${BASE}/coarse_ilu0.json")" \
       ". $(tail -n +2 <<< "${prog}")" "${base}" > "$2"
}

# Every config named in an experiment.conf, one per line.
referenced() {
    find "${EXPERIMENTS}" -name experiment.conf -not -path '*/results/*' | sort | while read -r conf; do
        ( CONFIGS=(); source "${conf}"; printf '%s\n' "${CONFIGS[@]}" )
    done | sort -u
}

case ${1:-} in
    "") sed -n '2,49p' "$0"; exit 1 ;;
    --all)
        mapfile -t names < <(referenced)
        for n in "${names[@]}"; do generate "${n}" "${HERE}/${n}.json"; done
        for f in "${HERE}"/*.json; do
            n=$(basename "${f}" .json)
            printf '%s\n' "${names[@]}" | grep -qx "${n}" || { echo "removing unreferenced ${n}.json"; rm "${f}"; }
        done
        echo "${#names[@]} configs" ;;
    --check)
        tmp=$(mktemp -d); trap 'rm -rf "${tmp}"' EXIT
        mapfile -t names < <(referenced)
        rc=0
        for n in "${names[@]}"; do
            generate "${n}" "${tmp}/${n}.json"
            if [ ! -f "${HERE}/${n}.json" ]; then
                echo "missing: ${n}.json"; rc=1
            elif ! cmp -s "${tmp}/${n}.json" "${HERE}/${n}.json"; then
                echo "stale:   ${n}.json"; rc=1
            fi
        done
        for f in "${HERE}"/*.json; do
            [ -e "${f}" ] || continue
            n=$(basename "${f}" .json)
            printf '%s\n' "${names[@]}" | grep -qx "${n}" || { echo "unreferenced: ${n}.json"; rc=1; }
        done
        dups=$(for f in "${tmp}"/*.json; do
                   echo "$(jq -S -c . "${f}" | md5sum | cut -c1-32) $(basename "${f}" .json)"
               done | sort | awk '{n[$1]++; l[$1]=l[$1]" "$2} END {for (k in n) if (n[k] > 1) print "duplicate:" l[k]}')
        [ -n "${dups}" ] && { echo "${dups}"; rc=1; }
        [ ${rc} -eq 0 ] && echo "ok: ${#names[@]} configs"
        exit ${rc} ;;
    *)
        for n in "$@"; do generate "${n}" "${HERE}/${n}.json"; echo "${n}.json"; done ;;
esac
