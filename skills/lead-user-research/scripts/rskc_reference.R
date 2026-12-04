# Invoke the external reference package rather than reimplementing its C/R code.
args <- commandArgs(trailingOnly=TRUE)
if (length(args) != 9L) stop("Invalid adapter arguments")
if (!requireNamespace("RSKC", quietly=TRUE) || as.character(packageVersion("RSKC")) != "2.4.2") stop("Install RSKC 2.4.2")
d <- as.matrix(read.table(args[1], sep="\t", header=FALSE, na.strings="NA", colClasses="numeric"))
out <- args[2]
RNGkind("Mersenne-Twister", "Inversion", "Rejection")
set.seed(as.integer(args[7]))
msg <- capture.output({
    fit <- RSKC::RSKC(d, ncl=as.integer(args[3]), alpha=as.numeric(args[4]),
                     L1=as.numeric(args[5]), nstart=as.integer(args[6]),
                     silent=TRUE, scaling=as.logical(args[8]), correlation=as.logical(args[9]))
})
emit <- function(v, filename) write.table(v, file=file.path(out, filename), sep="\t", quote=FALSE, row.names=FALSE, col.names=FALSE)
emit(fit$labels,"labels.tsv")
emit(fit$weights,"weights.tsv")
emit(fit$oW,"ow.tsv")
emit(fit$oE,"oe.tsv")
emit(fit$WBSS,"wbss.tsv")
writeLines(c(as.character(packageVersion("RSKC")), R.version.string, as.character(packageVersion("flexclust"))), file.path(out,"versions.tsv"))
writeLines(if(any(grepl("might not converge",msg,fixed=TRUE))) "REFERENCE_MAX_ITERATION_MESSAGE" else "REFERENCE_RETURNED", file.path(out,"status.tsv"))
